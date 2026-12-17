.PHONY: demo aws-build aws-deploy
PYTHON ?= python3.12
AWS_STACK ?= backupproof-hosted
AWS_REGION ?= ap-south-1

demo:
	$(PYTHON) -m venv .demo-venv
	.demo-venv/bin/python -m pip install -r requirements.txt
	npm run vercel-build
	.demo-venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8091

aws-build:
	sam validate --template-file aws-hosted.yaml --lint
	sam build --template-file aws-hosted.yaml

# Deliberate cloud action. Read docs/aws_hosted.md and set a budget alert first.
aws-deploy: aws-build
	aws sts get-caller-identity --region $(AWS_REGION)
	sam deploy --template-file .aws-sam/build/template.yaml --stack-name $(AWS_STACK) --region $(AWS_REGION) --resolve-image-repos --resolve-s3 --capabilities CAPABILITY_IAM
	npm run vercel-build
	bash scripts/publish_aws_site.sh "$(AWS_STACK)" "$(AWS_REGION)"
