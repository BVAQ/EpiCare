#!/bin/sh
# Idempotent: safe to re-run on every `make up`.
set -eu

mc alias set local http://minio:9000 "$S3_ACCESS_KEY" "$S3_SECRET_KEY"

for bucket in "$S3_BUCKET_EEG" "$S3_BUCKET_MEDIA"; do
  mc mb --ignore-existing "local/$bucket"
  # Patient data: never anonymous; access only through presigned URLs.
  mc anonymous set none "local/$bucket"
done

echo "buckets ready: $S3_BUCKET_EEG $S3_BUCKET_MEDIA"
