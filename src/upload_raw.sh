#!/usr/bin/env bash
# Upload the raw files to the S3 bucket of the Onyxia namespace.
set -euo pipefail
BUCKET="${LAB_BUCKET_NAME:-$KUBERNETES_NAMESPACE}"
aws s3 cp data/raw/ "s3://$BUCKET/football/raw/" --recursive
aws s3 ls "s3://$BUCKET/football/raw/" --recursive --human-readable
