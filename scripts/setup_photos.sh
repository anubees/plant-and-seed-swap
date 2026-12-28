#!/usr/bin/env bash
# Step B5, one time: a private photo bucket the web app can add to and read, but not delete from.
# Run as yourself (the project Owner) in Cloud Shell:  bash ~/plant-and-seed-swap/scripts/setup_photos.sh
set -euo pipefail
PROJECT_ID="${PROJECT_ID:-plant-and-seed-swap}"
REGION="${REGION:-us-central1}"   # Storage is only free in us-central1, us-east1, us-west1
PHOTO_BUCKET="${PHOTO_BUCKET:-${PROJECT_ID}-listing-photos}"
WEB_SA="plant-swap-web@${PROJECT_ID}.iam.gserviceaccount.com"
KEEP_DAYS="${KEEP_DAYS:-365}"

gcloud services enable storage.googleapis.com --project "$PROJECT_ID"

echo "== Private bucket in $REGION (public access blocked; IAM decides who can read)"
gcloud storage buckets create "gs://${PHOTO_BUCKET}" --project "$PROJECT_ID" --location "$REGION" \
  --uniform-bucket-level-access --public-access-prevention || echo "(bucket exists)"

echo "== Lifecycle rule: delete photos after ${KEEP_DAYS} days, so storage stays far under the free 5 GB"
cat > /tmp/photo-lifecycle.json <<JSON
{"rule": [{"action": {"type": "Delete"}, "condition": {"age": ${KEEP_DAYS}}}]}
JSON
gcloud storage buckets update "gs://${PHOTO_BUCKET}" --lifecycle-file=/tmp/photo-lifecycle.json

echo "== IAM on this bucket only: the web app may create and read photos (no delete, no overwrite)"
gcloud storage buckets add-iam-policy-binding "gs://${PHOTO_BUCKET}" \
  --member="serviceAccount:${WEB_SA}" --role=roles/storage.objectCreator
gcloud storage buckets add-iam-policy-binding "gs://${PHOTO_BUCKET}" \
  --member="serviceAccount:${WEB_SA}" --role=roles/storage.objectViewer

grep -q PHOTO_BUCKET ~/.bashrc || echo "export PHOTO_BUCKET=\"${PHOTO_BUCKET}\"" >> ~/.bashrc
echo "Done. Run 'source ~/.bashrc', then deploy with PHOTO_BUCKET in --set-env-vars."
