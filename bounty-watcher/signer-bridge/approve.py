import json
import sqlite3
import sys

from signer_bridge import read_config


def sign_transaction(request_data):
    raise RuntimeError(
        "No signing backend is configured. Review the request and configure your "
        "hardware-wallet integration before enabling wallet actions."
    )


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 approve.py <request_id>")
    config = read_config()
    with sqlite3.connect(config["database"]) as db:
        row = db.execute(
            "SELECT request, status FROM requests WHERE id = ?",
            (sys.argv[1],),
        ).fetchone()
        if row is None:
            raise SystemExit("Unknown request ID")
        request, status = row
        if status != "pending":
            raise SystemExit(f"Request is {status}, not pending")
        print(json.dumps(json.loads(request), indent=2, ensure_ascii=False))
        confirmation = input(f"Type APPROVE {sys.argv[1]} to continue: ")
        if confirmation != f"APPROVE {sys.argv[1]}":
            raise SystemExit("Approval cancelled")
        sign_transaction(json.loads(request))


if __name__ == "__main__":
    main()
