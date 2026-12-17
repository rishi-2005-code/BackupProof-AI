# Share the entire BackupProof AI dashboard (zero AWS expenditure)

GitHub Pages is a static fallback. It cannot execute the Python backend, OR-Tools, local Strands agents or DynamoDB. For the actual full dashboard, use a temporary, password-protected same-origin preview from your Mac. No AWS login or paid AWS resources are required. This is not a production security review or permanent hosting.

## Start locally

From the repo root, with existing Python and npm dependencies installed, Docker Desktop running, and Ollama qwen3:4b available:

```bash
docker start backupproof-dynamodb
source .venv/bin/activate
python -m scripts.serve_full_demo
```

The script builds the actual React frontend, serves it and all existing APIs together on loopback port 8090, and initializes a separate synthetic DynamoDB Local table. It prints a random password; enter username judge and that password at http://127.0.0.1:8090/. The original local servers are unchanged. Do not share the password in screenshots or commits. Test all modules locally first.

## Temporary HTTPS preview

Install Cloudflare's command-line client if needed: brew install cloudflared. In a separate Terminal tab:

```bash
cloudflared tunnel --url http://127.0.0.1:8090
```

Use the HTTPS trycloudflare.com address printed by Cloudflare and privately provide the generated credentials to the judges. Verify in a private browser window. Use fictional documents only. The URL is temporary, changes when restarted, and depends on the Mac, network and local services staying online. Slow agent requests may time out through the tunnel; the local workflow and deterministic fallback remain available. The preview is password protected, not a hardened production system; do not publish the password or upload private records. Stop cloudflared and the demo server with Ctrl+C after the session. Never tunnel the bare backend, Ollama, DynamoDB or Vite development server.

The existing GitHub Pages static demo remains available as the permanent fallback. The verification workflow also uploads the complete compiled React frontend separately; that artifact needs the backend to operate.

Cloudflare Quick Tunnels documentation: https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/

## Optional public, no-login preview

Stop the private preview server and run `python -m scripts.serve_full_demo --public` from the repository root. Keep the existing Cloudflare tunnel running. This serves the entire React dashboard without credentials. Deterministic APIs and report generation remain live. Only the bundled fictional PDF can be extracted; archive records are held in the current browser session. The guided advanced Strands stream is available with one review at a time and a two-minute cooldown. Other inference routes, visitor file upload, server archive access and unknown API paths are blocked. The public API uses a global concurrency and request-rate cap and smaller body limit. This is a temporary synthetic demo, not hardened public production hosting. Stop the tunnel when done. Private mode is unchanged and still offers the full local workflows.


### Live public workflow

The command centre shows actual connection checks, a clock, current environmental estimates refreshed every five minutes, and an explicit 72-hour forecast assessment. The advanced guided review invokes genuine local Strands tools with a global concurrency limit and two-minute request cooldown; stream heartbeats are transport signals, not agent progress. The scripted winter exercise remains selectable. Facility data and capacity outcomes are planning assumptions, not measured hospital operations. Public file uploads and shared database writes remain blocked. No paid AWS services are required.
