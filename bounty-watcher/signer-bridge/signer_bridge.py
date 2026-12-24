import json
import os
import secrets
import sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.error import URLError
from urllib.request import Request, urlopen


CONFIG_PATH = os.environ.get("CONFIG_PATH", "config.yaml")
MAX_BODY_BYTES = 64 * 1024


def read_config():
    with open(CONFIG_PATH, encoding="utf-8") as config_file:
        config = json.load(config_file)
    if not config.get("token") or config["token"].startswith("replace-"):
        raise ValueError("Set a non-placeholder signer bridge token in config.yaml")
    if not config.get("n8n_webhook_url"):
        raise ValueError("Set n8n_webhook_url in config.yaml")
    return config


def send_notification(webhook, request_data, request_id=None):
    if not webhook:
        return
    notification = {"request": request_data}
    if request_id:
        notification.update({
            "request_id": request_id,
            "approval_command": f"python3 approve.py {request_id}",
        })
    body = json.dumps(notification).encode("utf-8")
    request = Request(webhook, data=body, headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=20) as response:
        response.read(1024)


class BridgeHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        config = self.server.config
        if self.path != "/requests":
            self.send_error(404)
            return
        if not secrets.compare_digest(
            self.headers.get("Authorization", ""),
            f"Bearer {config['token']}",
        ):
            self.send_error(401)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_BODY_BYTES:
                raise ValueError("invalid request size")
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict):
                raise ValueError("request body must be an object")
            request_type = body.get("type")
            if request_type == "scope_finding":
                if not isinstance(body.get("finding"), dict):
                    raise ValueError("finding must be an object")
                send_notification(config.get("n8n_webhook_url", ""), body)
                self.send_response(202)
                self.end_headers()
                return
            if request_type != "wallet_action" or not isinstance(body.get("action"), dict):
                raise ValueError("unsupported request")
            request_id = secrets.token_urlsafe(12)
            request_json = json.dumps(body, ensure_ascii=False)
            with sqlite3.connect(config["database"]) as db:
                db.execute(
                    "INSERT INTO requests(id, request, status) VALUES(?, ?, 'pending')",
                    (request_id, request_json),
                )
            send_notification(config.get("n8n_webhook_url", ""), body, request_id)
        except (ValueError, json.JSONDecodeError) as error:
            self.send_error(400, str(error))
            return
        except (URLError, TimeoutError) as error:
            self.send_error(502, f"notification failed: {error}")
            return
        self.send_response(202)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"request_id": request_id}).encode("utf-8"))

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args))


def main():
    config = read_config()
    os.makedirs(os.path.dirname(config["database"]), exist_ok=True)
    with sqlite3.connect(config["database"]) as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS requests "
            "(id TEXT PRIMARY KEY, request TEXT NOT NULL, status TEXT NOT NULL)"
        )
    server = HTTPServer((config.get("host", "127.0.0.1"), int(config["port"])), BridgeHandler)
    server.config = config
    print(f"Signer bridge listening on {config.get('host')}:{config['port']}")
    server.serve_forever()


if __name__ == "__main__":
    main()
