# Plant and seed swap board

Neighbors sign in with Google, post seeds, cuttings and plants, make offers, and pass plants on, which grows a **plant family tree** 🌱. Optional photos, and a ✨ "What plant is this?" helper using Gemini's free tier.

Built as a learning project, designed to cost **$0**: a React + TypeScript site on **Cloudflare** (free plan) in front of a Python/Flask API on a **Google Cloud** Free Trial (Cloud Run, Firestore, Firebase Authentication / Identity Platform, Cloud Storage, Secret Manager), deployed by GitHub Actions with keyless sign-in to Google Cloud.

- **New to Google Cloud?** Start with the step-by-step guide: [docs/GUIDE.md](docs/GUIDE.md)
- Why it's built this way: [docs/ARCHITECTURE_DECISIONS.md](docs/ARCHITECTURE_DECISIONS.md)
- Every term explained: [docs/terms_explanation.md](docs/terms_explanation.md)
- The API (for the React site and a future mobile app): [docs/API.md](docs/API.md)
- The React site on Cloudflare: [guide Part D](docs/GUIDE.md#part-d-the-react-site-on-cloudflare)

## What's in this repo

| Path | What it is |
|---|---|
| `frontend/` | React + TypeScript site (Vite) and its Cloudflare Worker (`worker/index.ts`, `wrangler.jsonc`) |
| `web/` | The Flask app that runs on Cloud Run (`main.py`, templates, `static/app.js`, `requirements.txt`, `Procfile`) |
| `firestore.rules`, `firebase.json`, `.firebaserc` | Firestore security rules (deny all browser access) and the Firebase CLI settings that publish them |
| `scripts/config.sh` | Shared names (project, region, service accounts). `source` it in Cloud Shell |
| `scripts/setup_photos.sh` | One time: the private photo bucket and its IAM (guide step B5) |
| `scripts/setup_ai.sh` | One time: the Gemini key in Secret Manager and its IAM (step B7) |
| `scripts/setup_github_deploy.sh` | One time: lets this repo's GitHub Actions deploy, with no keys |
| `scripts/seed_sample_listings.py` | Adds 5 sample listings |
| `.github/workflows/check.yml` | On every push and pull request: Python tests, and the React type check and build |
| `.github/workflows/deploy.yml` | On push to `main` (changes under `web/`) or by hand: deploy the API to Cloud Run |
| `.github/workflows/frontend.yml` | Pull requests: type check and build. Push to `main` (changes under `frontend/`): deploy to Cloudflare |
| `tests/` | Quick tests with fake Firestore, no Google Cloud needed |

## Deploy from GitHub

You need the Google Cloud setup from [the guide's Part A](docs/GUIDE.md#part-a-set-up-the-project-one-time) first (project, APIs, database, sign-in, the three service accounts and their roles). Then:

1. **Make the repo.** On github.com, create a new repository (private is fine) and push this folder to it. From Cloud Shell:
   ```bash
   cd ~/plant-and-seed-swap
   git init -b main && git add . && git commit -m "Plant swap board"
   git remote add origin https://github.com/anubees/plant-and-seed-swap.git
   git push -u origin main
   ```
   GitHub asks for a password: use a [personal access token](https://github.com/settings/tokens) with `repo` access, not your account password.
2. **Let GitHub deploy, with no keys** (as the project Owner, in Cloud Shell):
   ```bash
   bash scripts/setup_github_deploy.sh anubees/plant-and-seed-swap
   ```
3. **Add the repository variables** it prints, in GitHub under **Settings > Secrets and variables > Actions > Variables**. None of them are secrets.
4. **Deploy:** GitHub **Actions** tab > **deploy** > **Run workflow**. After that, every push to `main` that changes `web/` deploys by itself. The site address is shown on the run's summary page.

The site is made public once, by the Owner, not by the workflow (the deployer isn't allowed to change who can visit, on purpose):
```bash
gcloud run services add-iam-policy-binding plant-swap-web --region us-central1 \
  --member=allUsers --role=roles/run.invoker
```

### How the keyless sign-in works (IAM lesson)

```
GitHub Actions run ──OIDC token: "repo X, branch main"──▶ Workload Identity Federation
      (pool "github", provider "plant-swap-repo": only admits repo X on main)
                     ──▶ 1-hour token for plant-swap-deployer ──▶ gcloud run deploy
```

- No service account key exists anywhere, so there's nothing in GitHub that could leak and work forever.
- The provider's **attribute condition** rejects tokens from any other repo or branch, so a fork or a feature branch can't deploy.
- The deployer can only deploy (Cloud Run Source Developer, Service Usage Consumer, and act as the web and build accounts). It can't read the Gemini secret, delete data, or make the site public.
- The workflow uses a GitHub **environment** called `production`. In **Settings > Environments** you can add yourself as a required reviewer, so each deploy waits for your click.

## The React site on Cloudflare

After the API is deployed, follow [guide Part D](docs/GUIDE.md#part-d-the-react-site-on-cloudflare): a free Cloudflare account, two GitHub secrets (`CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`), one variable (`API_ORIGIN`), run the **frontend** workflow, and add the workers.dev address to Firebase's authorized domains.

## Staying at $0

Same rules as [the guide's cost section](docs/GUIDE.md#why-this-costs-0). The GitHub part adds:

| Piece | Cost | Guard |
|---|---|---|
| Workload Identity Federation, IAM | Free | |
| GitHub Actions | Free for public repos; private repos on GitHub Free get 2,000 minutes a month | Each deploy takes about 3 to 5 minutes; checks about 1 |
| Cloud Build (each deploy) | 2,500 free build-minutes a month, shared with your other projects | Deploys only run when `web/` changes on `main`, one at a time |
| Artifact Registry | 0.5 GB free | The cleanup policy from guide step A8 keeps 2 images |
| Cloudflare static files | Free, unlimited | |
| Cloudflare Worker code | 100,000 requests a day free | Only `/api`, `/photo` and `/plant` run it; photos are cached; past the limit it errors, never bills |

## Things kept out of git on purpose

- Your **billing account ID**: put it in `scripts/config.sh` only in your Cloud Shell copy, or `export BILLING_ACCOUNT=...` before sourcing it.
- The **Gemini API key** and the **OAuth client secret**: they live only in Secret Manager and in the Google Cloud console.
- Any **service account key**: never create one. This project doesn't need any.
- The **Cloudflare API token**: only in GitHub secrets.

## Run the tests

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r web/requirements.txt -r tests/requirements.txt
pytest -q tests
cd frontend && npm install && npm run build   # React type check + build
```
