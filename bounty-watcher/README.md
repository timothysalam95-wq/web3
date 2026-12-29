# bounty-watcher

A headless monitor for public bounty-program pages. It matches configured
chain names, detects new or changed matching records, and sends them to a
separate host-side signer bridge. The scraper container has no wallet access.

## Setup

1. Edit `scraper/config.yaml`. It is JSON-formatted YAML, so it can be read
   with Python's standard library. Configure the target chains, poll interval,
   sources, bridge token, and bridge URL. The default HTML mode finds matching
   linked text; sites that render their program lists dynamically should use a
   public JSON feed instead by setting `format` to `json`.
   Optional Ollama triage can be enabled by setting `ollama.enabled` to `true`
   and providing a model already available in your Ollama server. The default
   endpoint assumes Ollama is running on the Docker host. Its concise summary
   is included in the n8n finding notification; triage failures are logged and
   the original finding is still delivered.
2. Set the same long random token in `scraper/config.yaml` and
   `signer-bridge/config.yaml`. Set `n8n_webhook_url` in the bridge config to
   your n8n webhook.
3. On the host, start the bridge and then launch Docker:

   ```sh
   cd signer-bridge
   python3 signer_bridge.py
   ```

   In another host terminal:

   ```sh
   cd bounty-watcher
   docker compose up --build
   ```

   Or use `./scripts/start.sh` to launch the three-window tmux session.

4. Review the n8n notification and request details. `approve.py` displays the
   stored request and requires typing its exact ID, but deliberately refuses
   to sign until a hardware-wallet backend is implemented in
   `sign_transaction()`.

The bridge binds on all host interfaces so the container can reach it. Protect
port 8765 with host firewall rules and keep the shared bearer token private.
Use HTTPS or a trusted private network if the bridge is reachable beyond the
local Docker host.

## Sources and limitations

The included source URLs are starting points, not guaranteed structured APIs.
HTML mode only extracts anchor text, so JavaScript-rendered program listings
may not appear. For reliable change detection, configure public JSON endpoints
that return records as a list or under `programs`/`data`; records should have
`name` or `title`, and ideally `url`. The scraper stores fingerprints in a Docker volume and posts each new or
changed match to the host bridge for n8n notification. Findings do not create
approval requests. The bridge accepts separate authenticated `wallet_action`
requests for cases that genuinely require a human-reviewed wallet action;
this scraper never creates those requests. It does not execute PoCs, access
private program data, or sign transactions.

Use the public-source terms and rate limits for each provider. Increase the
poll interval if a source requests lower traffic.

## Claude Code scraper co-pilot

This branch adds a project-scoped Claude Code skill for public programme-listing research and scraper maintenance. The Awarexone Web3 skills repository is linked as a pinned Git submodule under `vendor/awarexone-web3-skills/`; it remains a separate upstream project and is not copied into the scraper's runtime image.

From the top-level `web3` repository, initialise the pinned reference:

```sh
git submodule update --init --recursive
```

Then start Claude Code from this `bounty-watcher` directory:

```sh
./scripts/claude-copilot.sh
```

Claude Code will load `CLAUDE.md` and `.claude/skills/bounty-watcher-scraper-copilot/SKILL.md`. The co-pilot is limited to public programme metadata collection and offline parser development. It does not scan programme targets, operate the signer bridge, sign transactions, or run live-chain PoCs. Review proposed source changes and approve any new live source before enabling polling.
