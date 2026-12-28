#!/usr/bin/env bash
# Step B7, one time: put your Gemini API key in Secret Manager and let only the web app read it.
# Run as yourself (the project Owner) in Cloud Shell:  bash ~/plant-and-seed-swap/scripts/setup_ai.sh
# Get the key first at https://aistudio.google.com/apikey (see README step B7).
set -euo pipefail
PROJECT_ID="${PROJECT_ID:-plant-and-seed-swap}"
WEB_SA="plant-swap-web@${PROJECT_ID}.iam.gserviceaccount.com"
SECRET="gemini-api-key"

gcloud services enable secretmanager.googleapis.com --project "$PROJECT_ID"

# The key is typed (pasted) here and never shown or saved in your shell history.
read -rsp "Paste your Gemini API key and press Enter: " KEY; echo
[ -n "$KEY" ] || { echo "No key given."; exit 1; }

if gcloud secrets describe "$SECRET" --project "$PROJECT_ID" >/dev/null 2>&1; then
  echo "== Secret exists: adding a new version, and turning off the old ones (free tier = 6 active versions)"
  OLD=$(gcloud secrets versions list "$SECRET" --project "$PROJECT_ID" --filter="state=ENABLED" --format="value(name)")
  printf '%s' "$KEY" | gcloud secrets versions add "$SECRET" --project "$PROJECT_ID" --data-file=-
  for v in $OLD; do gcloud secrets versions disable "$v" --secret "$SECRET" --project "$PROJECT_ID" --quiet; done
else
  echo "== Creating secret $SECRET"
  printf '%s' "$KEY" | gcloud secrets create "$SECRET" --project "$PROJECT_ID" \
    --replication-policy=automatic --data-file=-
fi
unset KEY

echo "== IAM on this one secret: the web app may read it. Nobody else needs to."
gcloud secrets add-iam-policy-binding "$SECRET" --project "$PROJECT_ID" \
  --member="serviceAccount:${WEB_SA}" --role=roles/secretmanager.secretAccessor
echo "Done. Deploy with:  --set-secrets GEMINI_API_KEY=${SECRET}:latest  (README step B7)."
