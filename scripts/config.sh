# Shared settings for the plant swap board. Both of you use this same file.
# In Cloud Shell:  source ~/plant-swap/scripts/config.sh
# ME is filled in automatically with whoever is signed in, so it differs per person.
export PROJECT_ID="${PROJECT_ID:-plant-and-seed-swap}"
export REGION="${REGION:-us-central1}"   # free-tier region; keep it
export BILLING_ACCOUNT="${BILLING_ACCOUNT:-PASTE-YOUR-BILLING-ACCOUNT-ID}"   # from: gcloud billing accounts list (kept out of git)
export WEB_SA="plant-swap-web@${PROJECT_ID}.iam.gserviceaccount.com"
export BUILD_SA="plant-swap-build@${PROJECT_ID}.iam.gserviceaccount.com"
export DEPLOYER_SA="plant-swap-deployer@${PROJECT_ID}.iam.gserviceaccount.com"
# Step B2: the apiKey from the firebaseConfig you saved in A5 (Firebase console,
# gear icon > Project settings > Your apps). It's not a secret; it only names the project.
export FIREBASE_API_KEY="${FIREBASE_API_KEY:-PASTE-YOUR-apiKey-HERE}"
export ME="$(gcloud config get-value account 2>/dev/null)"
gcloud config set project "$PROJECT_ID" >/dev/null 2>&1
echo "Project: $PROJECT_ID   Region: $REGION   You: $ME"
