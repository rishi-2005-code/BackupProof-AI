# Local demo runbook

Tested on Apple Silicon macOS using Python 3.12. Run setup from repository root, after creating the venv and installing requirements as described in the README. Keep all services bound to loopback. Do not deploy or use real AWS credentials for this local demo.

## 1. Ollama

Start the installed Ollama service (Homebrew installation: `brew services start ollama`), then run `ollama pull qwen3:4b` if the model is not already present. Check `ollama list`. The app uses `http://127.0.0.1:11434`. Do not start a second server if one is already running.

## 2. DynamoDB Local

Start Docker Desktop and confirm `docker info` works. For a new installation only:

```bash
docker run -d --name backupproof-dynamodb -p 127.0.0.1:8001:8000 -v backupproof-db:/home/dynamodblocal/data amazon/dynamodb-local -jar DynamoDBLocal.jar -sharedDb -dbPath ./data
```

If the container already exists, run `docker start backupproof-dynamodb` if stopped. If logs show SQLite error 14 (unable to open database file), inspect directory ownership and repair the dedicated volume as follows:

```bash
docker exec backupproof-dynamodb sh -c 'id; ls -ld /home/dynamodblocal/data'
docker exec -u 0 backupproof-dynamodb chown -R "$(docker exec backupproof-dynamodb id -u):$(docker exec backupproof-dynamodb id -g)" /home/dynamodblocal/data
docker restart backupproof-dynamodb
```

Check `docker logs --tail 20 backupproof-dynamodb`, then run `python -m backend.engine.assessment_store` with the project venv active. It creates or verifies the table, writes a test record, reads/lists and removes that test record. Existing assessment records are not intentionally removed. The database uses dummy local credentials and port 8001.

## 3. Start the application

In separate Terminal tabs, from the repository root:

```bash
source .venv/bin/activate
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8080
```

```bash
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

## 4. Optional local serverless endpoint (required for full QA)

In another tab, from the repository root:

```bash
source .venv/bin/activate
python infrastructure/serverless/package.py
export DOCKER_HOST="$(docker context inspect "$(docker context show)" --format '{{.Endpoints.docker.Host}}')"
python infrastructure/serverless/verify.py
```

The first SAM invocation may download a public Lambda runtime image. Start HTTP emulation:

```bash
AWS_ACCESS_KEY_ID=localdemo AWS_SECRET_ACCESS_KEY=localdemo AWS_SESSION_TOKEN= AWS_EC2_METADATA_DISABLED=true SAM_CLI_TELEMETRY=0 sam local start-api --template infrastructure/serverless/template.yaml --host 127.0.0.1 --port 3001 --region us-east-1 --skip-pull-image
```

The local package is generated from the current engine and ignored by Git. Rebuild after engine edits. The runtime is ARM64 as tested on the MacBook; other hosts may require architecture changes. No cloud deployment is performed.

## 5. Full QA and troubleshooting

From a free tab with the project venv active, install `requirements-dev.txt` and Chromium as in the README and run `python scripts/verify_local.py --live-agents`. The script uses the bundled fictional sample PDF and fixed loopback ports. Live inference may take minutes; the test has bounded browser waits. See [verification](verification.md). If the ports are occupied, check what is running before stopping anything. Stop only the project's own dev servers with Ctrl+C; preserve the database volume if saved assessments are needed.
