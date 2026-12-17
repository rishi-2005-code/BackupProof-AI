#!/usr/bin/env bash
set -euo pipefail
stack="${1:?stack name required}"
region="${2:?region required}"
output() { aws cloudformation describe-stacks --stack-name "$stack" --region "$region" --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue | [0]" --output text; }
bucket="$(output Bucket)"
distribution="$(output DistributionId)"
test -f dist/index.html
[[ "$bucket" != None && "$distribution" != None && -n "$bucket" && -n "$distribution" ]]
aws s3 sync dist/ "s3://$bucket/" --region "$region" --cache-control 'public,max-age=300'
aws cloudfront create-invalidation --distribution-id "$distribution" --paths '/*'
echo "Judge URL: $(output JudgeUrl)"
