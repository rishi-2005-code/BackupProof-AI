# Optional real AWS deployment (not yet deployed)

The SAM image packages the actual guarded FastAPI app and solver behind HTTP API Gateway. CloudFront routes /api/* to the gateway and serves the built React site from a private encrypted S3 bucket using origin access control. The public gateway is throttled; this is not a production security audit or spend cap. API Gateway's synchronous timeout may reject longer analyses. Vercel remains unchanged.

Prerequisites: AWS CLI credentials/profile in an account you control, SAM CLI, Docker, Node and permission to deploy CloudFormation, IAM, Lambda, API Gateway, ECR, S3 and CloudFront. Review pricing, create a budget alert and confirm resource permissions before running. Cloud usage can cost money. Do not put credentials in GitHub or chat.

Run from the repository root:

    aws sts get-caller-identity
    make aws-deploy AWS_REGION=ap-south-1

After CloudFront deployment and invalidation complete, use the stack JudgeUrl output. Run the public release verification script against the CloudFront URL, check browser console and compare solver results. Cloud deployment is not claimed until observed. SAM validation/build and actual AWS smoke tests remain required.

Bedrock is deliberately not exposed on the anonymous public API: a public inference endpoint could cause uncontrolled spend. The existing local operator-only Strands runner supports real Bedrock via the BACKUPPROOF_BEDROCK_MODEL_ID environment variable and AWS_REGION, using your configured AWS credential chain. Start the local backend with those variables set, then run genuine Red/Blue agents in the guided crisis or judge workflow. Use an account-enabled model ID and scoped bedrock:InvokeModel/InvokeModelWithResponseStream permissions. Bedrock invocation can incur charges. Verify actual tool traces and mode=bedrock; do not describe the SDK-only hosted review as Bedrock inference.

Cleanup: empty only the stack-created SiteBucket, then sam delete --stack-name backupproof-hosted --region ap-south-1. Verify ECR, log groups and any SAM-managed buckets separately. Do not delete unrelated resources.

Local one-command deterministic demo: make demo (Python 3.12 and Node required). Open http://127.0.0.1:8091/?demo=lucknow#judge-demo. It does not need Ollama, Docker or AWS credentials. Genuine local model inference is a separate optional workflow.
