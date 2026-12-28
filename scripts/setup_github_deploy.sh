#!/usr/bin/env bash
# One time: let GitHub Actions in ONE repo (main branch only) deploy as plant-swap-deployer. No keys.
# Run as yourself (the project Owner) in Cloud Shell:
#   bash scripts/setup_github_deploy.sh YOUR-GITHUB-NAME/YOUR-REPO
#
# What it builds (all free; IAM and Workload Identity Federation cost nothing):
#   pool "github"  ->  provider "plant-swap-repo" that trusts GitHub's token issuer, but only
#   admits tokens from that repo's main branch  ->  the deployer service account lets that
#   repo impersonate it (roles/iam.workloadIdentityUser).
set -euo pipefail
REPO="${1:?Usage: bash scripts/setup_github_deploy.sh OWNER/REPO}"
[[ "$REPO" == */* ]] || { echo "Give the repo as OWNER/REPO, for example ethan/plant-swap"; exit 1; }
PROJECT_ID="${PROJECT_ID:-plant-and-seed-swap}"
REGION="${REGION:-us-central1}"
DEPLOYER_SA="plant-swap-deployer@${PROJECT_ID}.iam.gserviceaccount.com"
POOL="github"
PROVIDER="plant-swap-repo"

gcloud services enable iam.googleapis.com iamcredentials.googleapis.com sts.googleapis.com --project "$PROJECT_ID"
PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')

echo "== Workload identity pool: a place for identities that live outside Google (here, GitHub)"
gcloud iam workload-identity-pools describe "$POOL" --project "$PROJECT_ID" --location global >/dev/null 2>&1 || \
  gcloud iam workload-identity-pools create "$POOL" --project "$PROJECT_ID" --location global \
    --display-name "GitHub Actions"

echo "== Provider: trust GitHub's tokens, but only from ${REPO} on main"
CONDITION="assertion.repository == '${REPO}' && assertion.ref == 'refs/heads/main'"
MAPPING="google.subject=assertion.sub,attribute.repository=assertion.repository,attribute.ref=assertion.ref,attribute.actor=assertion.actor"
if gcloud iam workload-identity-pools providers describe "$PROVIDER" --project "$PROJECT_ID" \
     --location global --workload-identity-pool "$POOL" >/dev/null 2>&1; then
  gcloud iam workload-identity-pools providers update-oidc "$PROVIDER" --project "$PROJECT_ID" \
    --location global --workload-identity-pool "$POOL" \
    --attribute-mapping "$MAPPING" --attribute-condition "$CONDITION"
else
  gcloud iam workload-identity-pools providers create-oidc "$PROVIDER" --project "$PROJECT_ID" \
    --location global --workload-identity-pool "$POOL" --display-name "plant swap repo" \
    --issuer-uri "https://token.actions.githubusercontent.com" \
    --attribute-mapping "$MAPPING" --attribute-condition "$CONDITION"
fi

echo "== IAM on the deployer account only: runs of ${REPO} may act as it"
gcloud iam service-accounts add-iam-policy-binding "$DEPLOYER_SA" --project "$PROJECT_ID" \
  --role roles/iam.workloadIdentityUser \
  --member "principalSet://iam.googleapis.com/projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/${POOL}/attribute.repository/${REPO}"

cat <<MSG

Done. Wait about 5 minutes for IAM to settle. Then in GitHub, open the repo:
Settings > Secrets and variables > Actions > Variables tab > New repository variable, and add:

  GCP_PROJECT_ID    ${PROJECT_ID}
  GCP_REGION        ${REGION}
  WIF_PROVIDER      projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/${POOL}/providers/${PROVIDER}
  FIREBASE_API_KEY  ${FIREBASE_API_KEY:-<your Firebase web apiKey>}
  PHOTO_BUCKET      ${PHOTO_BUCKET:-<leave out until step B5>}
  ENABLE_AI         true   (only after step B7)

None of these are secrets, so they are variables, not secrets.
Then: Actions tab > deploy > Run workflow.
MSG
