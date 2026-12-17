# BackupProof AI — local AWS SAM demo

Run setup_step31.py from the project virtual environment to stage a minimal package containing the current simulation and digital twin source. Re-run it when either engine changes. The staged package is ignored by Git. No cloud services are provisioned.

Run `python infrastructure/serverless/verify.py` from the root with Docker running to invoke the Lambda and verify parity with the existing simulator. Then `sam local start-api --template infrastructure/serverless/template.yaml --host 127.0.0.1 --port 3001 --region us-east-1` exposes `GET /simulation?scenario=cold_fog` locally. Use dummy AWS credentials for SAM. The runtime image may need a public download. The existing FastAPI app, local Strands agent and DynamoDB archive are separate; this adapter does not deploy or connect them to Lambda. All results are synthetic planning estimates.
