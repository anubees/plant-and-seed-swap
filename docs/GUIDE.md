# Plant swap board: a step-by-step GCP guide

Neighbors sign in with their Google account, post seeds, cuttings and plants they want to trade, and send swap offers on each other's posts. When the owner accepts an offer, both people see each other's email so they can meet up.

> **Why is it built this way?** See [Architectural decisions](ARCHITECTURE_DECISIONS.md): why Firestore and not the other GCP databases, why Firebase sign-in, Python, the region, and more.
>
> **New to a word?** See [Terms explained](terms_explanation.md): every term in this guide, in plain language.

This guide is written for someone **new to Google Cloud (GCP)**. Every step says what to do, what it means, and how to check that it worked. It also explains why the whole thing costs **$0**.

> **Using the GitHub repo?** Code paths here match the repo. Instead of uploading files or running `create_web_files.sh`, `git clone` the repo in Cloud Shell, and see [the repo README](../README.md#deploy-from-github) to deploy from GitHub Actions.

**Status:** setup guide plus working code for steps B1 to B4 (board, Google sign-in, posting, offers), B5 (photos), B6 (plant family trees) and B7 ("What plant is this?" with Gemini) in `web/`. Prices were checked on 2026-12-19 (sources at the bottom).

---

## Contents

1. [How the app fits together](#1-how-the-app-fits-together)
2. [Words you'll see](#2-words-youll-see)
3. [Before you start](#3-before-you-start)
4. [Part A: Set up the project (one time)](#part-a-set-up-the-project-one-time)
5. [Part B: Build and deploy the app, step by step](#part-b-build-and-deploy-the-app-step-by-step)
6. [Part C: IAM practice exercises](#part-c-iam-practice-exercises)
7. [Part D: The React site on Cloudflare](#part-d-the-react-site-on-cloudflare)
8. [Why this costs $0](#why-this-costs-0)
9. [Working with a partner](#working-with-a-partner)
10. [Clean up when you're done](#clean-up-when-youre-done)
11. [Decisions and guesses](#decisions-and-guesses)
12. [Sources](#sources)

---

## 1. How the app fits together

```
 Browser ──"Sign in with Google" popup──▶ Firebase Authentication
    │                                        │ gives the browser a signed "ID token"
    │ every request carries that token       ▼
    └──────────▶ plant-swap-web  (Cloud Run, Python + Flask) ──▶ Firestore database
                   public website, runs as its own                 (listings, offers, users)
                   service account "plant-swap-web"
```

- The **browser** only talks to Firebase to sign in. Firebase hands back an **ID token**, a signed note that says "this is Dana, dana@gmail.com".
- The **Flask app** receives every request, checks the token, and then reads or writes the database. It is the only thing allowed to touch the data.
- **Firestore** stores the listings and offers. Its security rules block all direct access from browsers, so nobody can skip your app's checks.

This is the same shape as the photo tagger's web app, plus a sign-in step.

---

## 2. Words you'll see

| Word | What it means here |
|---|---|
| **Project** | A folder that holds everything for one app: its database, its website, its permissions. You'll create one called `plant-and-seed-swap`. |
| **Billing account** | Where costs would be charged. Yours is the Free Trial, which can't charge your card (see [Why this costs $0](#why-this-costs-0)). |
| **Region** | Where the computers that run your stuff physically are. We use `us-central1`, which is Iowa. Anyone, anywhere, can still use the app. |
| **API** | Each Google Cloud product is an "API" that you switch on for your project before you can use it. Switching one on is free. |
| **Cloud Run** | Runs your web app. It starts when someone visits and shuts down to zero when nobody does, so idle time costs nothing. |
| **Firestore** | A database that stores "documents" (like small JSON records) grouped in "collections". |
| **Firebase** | Google's app toolkit. It sits on top of the same GCP project. We use its **Authentication** part for Google sign-in. |
| **Identity Platform** | The Google Cloud name for the engine behind Firebase Authentication. Same thing, same free allowance. |
| **IAM** | Identity and Access Management: the rules for **who** can do **what** on **which** resource. |
| **Principal** | A "who" in IAM: your Google account, a friend's account, a service account, or `allUsers` (anyone on the internet). |
| **Service account** | An account for a program instead of a person. The web app runs as one, so it only gets the permissions you give it. |
| **Role** | A named bundle of permissions, like "Cloud Run Admin". You give a role to a principal on a resource. That pairing is a **binding**. |
| **Impersonation** | You temporarily act as a service account, without downloading any password file (key). |
| **Cloud Shell** | A free Linux terminal in your browser with all Google Cloud tools already installed. We'll use it for every command. |

---

## 3. Before you start

You need:

1. **A Google account** (a normal Gmail account is fine).
2. **The Google Cloud Free Trial.** If you set it up for the photo tagger, you already have it. If not, go to [cloud.google.com/free](https://cloud.google.com/free), click **Get started for free**, and follow the steps. Google asks for a card to confirm you're a real person, but the trial **never charges it** unless you click **Upgrade** yourself.
3. **Cloud Shell.** Open the [Google Cloud console](https://console.cloud.google.com), then click the **>_** icon (Activate Cloud Shell) at the top right. A terminal opens at the bottom of the page. Cloud Shell is free.

> **Tip for Windows users:** Cloud Shell runs in the browser, so you don't need to install anything on your PC, and every command below works exactly as written. Copy a block, paste it into Cloud Shell, press Enter.

> **Tip:** Cloud Shell forgets your variables (like `PROJECT_ID`) when it restarts. If a command complains about an empty value, re-run the **A0** block below first.

---

## Part A: Set up the project (one time)

About 30 to 45 minutes. Nothing here costs money.

### A0. Set your names (run this every time you open Cloud Shell)

The project ID is `plant-and-seed-swap`. Project IDs are unique across all of Google Cloud and permanent, and neighbors see it in the sign-in popup (`plant-and-seed-swap.firebaseapp.com`). If step A1 says the ID is already taken, add a short number (like `plant-and-seed-swap-26`) and change it in this block.

```bash
export PROJECT_ID="plant-and-seed-swap"   # if this ID is taken, add a short number, e.g. plant-and-seed-swap-26
export REGION="us-central1"
export BILLING_ACCOUNT="PASTE-YOUR-BILLING-ACCOUNT-ID"   # from the table below
export WEB_SA="plant-swap-web@${PROJECT_ID}.iam.gserviceaccount.com"
export BUILD_SA="plant-swap-build@${PROJECT_ID}.iam.gserviceaccount.com"
export DEPLOYER_SA="plant-swap-deployer@${PROJECT_ID}.iam.gserviceaccount.com"
export ME="$(gcloud config get-value account)"
echo "Project: $PROJECT_ID   Region: $REGION   You: $ME"
```

**What this does:** stores names in variables so later commands are shorter and typo-free. Nothing is created yet.

**Make it stick, and share it with a partner.** The same values are saved in [`scripts/config.sh`](scripts/config.sh). Upload the `plant-swap` folder to Cloud Shell once (**⋮ More**, then **Upload**), then run this once to load the settings every time Cloud Shell opens:

```bash
echo 'source ~/plant-swap/scripts/config.sh' >> ~/.bashrc
source ~/.bashrc
```

Each person has their own Cloud Shell, so a partner does the same two steps in theirs. The values come out identical except `ME`, which is always whoever is signed in. That's what you want: the grants in A7 and Part C use `ME` to mean "the person running the command". A partner also needs access to the project first (see [Working with a partner](#working-with-a-partner)).

### A1. Create the project and connect it to the Free Trial

```bash
gcloud projects create "$PROJECT_ID" --name="plant-and-seed-swap"
gcloud config set project "$PROJECT_ID"
gcloud billing accounts list
```

The last command shows a table. Your Free Trial billing account ID is in the first column, like `XXXXXX-XXXXXX-XXXXXX`. Put it in `BILLING_ACCOUNT` (it is kept out of this repo on purpose). Check that it appears in the table with `OPEN: True`, then link it:

```bash
gcloud billing projects link "$PROJECT_ID" --billing-account="$BILLING_ACCOUNT"
```

**What just happened:** you made a new, empty project and told Google which billing account it belongs to. Most products refuse to work without a billing account, even when usage is free.

**Why a new project instead of reusing the photo tagger's:** Firestore's free allowance covers only **one database per project**, and the photo tagger already uses its project's database. A new project gets its own free database and its own free sign-in allowance.

**Check it worked:** `gcloud billing projects describe "$PROJECT_ID"` should show `billingEnabled: true`.

### A2. Add a $1 budget alert (2 minutes, in the console)

1. In the console, open the menu (☰), then **Billing**, then **Budgets & alerts**.
2. Click **Create budget**. Name it `plant-swap-alert`.
3. Scope: leave **All projects** selected. Click **Next**.
4. Amount: **Specified amount**, `$1`. Click **Next**.
5. Keep the alerts at 50%, 90% and 100%, and make sure **Email alerts to billing admins** is ticked. Click **Finish**.

**What this does:** emails you if anything starts costing money, including spending of trial credit. A budget **only warns**, it never stops anything. Your real protection is that the trial can't charge your card.

### A3. Switch on the APIs

```bash
gcloud services enable \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  firestore.googleapis.com \
  identitytoolkit.googleapis.com \
  firebase.googleapis.com \
  iam.googleapis.com \
  logging.googleapis.com
```

**What this does:** turns on each product for this project. Switching an API on is free; you only pay for usage, and our usage stays inside the free allowances.

| API | Used for |
|---|---|
| `run` | Cloud Run, which hosts the web app |
| `cloudbuild` | Turns your Python code into a container when you deploy |
| `artifactregistry` | Stores those containers |
| `firestore` | The database |
| `identitytoolkit` | Identity Platform, the sign-in engine |
| `firebase` | Lets the Firebase console manage this project |
| `iam` | Service accounts and roles |
| `logging` | App logs you can read in Logs Explorer |

**Check it worked:** `gcloud services list --enabled` lists them. This takes a minute or two.

### A4. Create the database

```bash
gcloud firestore databases create --location="$REGION" --type=firestore-native
```

Then add the indexes the app needs to show "open listings, newest first" (with and without a kind filter):

```bash
gcloud firestore indexes composite create --collection-group=listings \
  --field-config=field-path=status,order=ascending \
  --field-config=field-path=createdAt,order=descending

gcloud firestore indexes composite create --collection-group=listings \
  --field-config=field-path=status,order=ascending \
  --field-config=field-path=kind,order=ascending \
  --field-config=field-path=createdAt,order=descending
```

**What this does:** creates the project's one free database, called `(default)`, in Iowa. Indexes let Firestore answer sorted, filtered queries quickly. Indexes are free.

**Don't:** create a second database, or pick the "Enterprise" edition. Neither gets the free allowance.

**Check it worked:** in the console, open **Firestore**. You'll see `(default)`, and under **Indexes** two entries (they say "Building" for a few minutes).

### A5. Turn on Google sign-in (Firebase console)

1. Go to [console.firebase.google.com](https://console.firebase.google.com) and click **Create a project** (or **Add project**).
2. At the bottom, choose **Add Firebase to a Google Cloud project**, and pick your `plant-and-seed-swap` project. Accept the terms.
3. When asked about **Google Analytics**, switch it **off** (we don't need it). Click **Add Firebase**.
4. In the left menu, open **Build**, then **Authentication**, then **Get started**.
5. On the **Sign-in method** tab, click **Google**, switch on **Enable**, choose your email as the support email, and click **Save**.
6. **Leave every other provider off.** Phone sign-in sends text messages, and those are billed.
7. Register the website: click the gear icon, then **Project settings**. Under **Your apps**, click the **</>** (web) icon. Name it `plant-swap-web`. **Don't** tick Firebase Hosting. Click **Register app**.
8. Firebase shows a `firebaseConfig` block with `apiKey`, `authDomain`, `projectId` and more. **Save it somewhere** (a note is fine). The app's sign-in page needs it.

> **Is the `apiKey` a secret?** No. Firebase web keys are meant to be in the page. They only identify your project. What protects your data is the token check in the Flask app and the Firestore rules in the next step.

> **If sign-in fails later with `CONFIGURATION_NOT_FOUND`, "Error updating Google", or `redirect_uri_mismatch`** (this happened to us on 2026-12-24): the Firebase console can show the sign-in screens without the project's sign-in settings actually existing. The fix that worked, all in Cloud Shell:
> 1. Create the settings: `curl -s -X POST "https://identitytoolkit.googleapis.com/v2/projects/$PROJECT_ID/identityPlatform:initializeAuth" -H "Authorization: Bearer $(gcloud auth print-access-token)" -H "x-goog-user-project: $PROJECT_ID"`
> 2. In **Google Auth Platform**, set up the consent screen (External) and create a **Web application** client with redirect URI `https://PROJECT_ID.firebaseapp.com/__/auth/handler` and JavaScript origins for `https://PROJECT_ID.firebaseapp.com` and your `run.app` URL.
> 3. Register that client for Google sign-in: `POST https://identitytoolkit.googleapis.com/admin/v2/projects/$PROJECT_ID/defaultSupportedIdpConfigs?idpId=google.com` with body `{"clientId":"…","clientSecret":"…","enabled":true}` (same headers plus `Content-Type: application/json`).
> 4. Re-add your `run.app` host under **Authorized domains**.
> Keep the client secret out of chats and files.

**Lock the database to browsers:** open the rules page directly at [console.firebase.google.com/project/plant-and-seed-swap/firestore/rules](https://console.firebase.google.com/project/plant-and-seed-swap/firestore/rules). (In the menu it's under **Databases & Storage** or **Build**, then **Firestore**, then the **Rules** tab; Firebase moves menu items around now and then.) Replace everything with:

```
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    match /{document=**} {
      allow read, write: if false;
    }
  }
}
```

Click **Publish**.

**What this does:** browsers can't read or write the database directly at all. The Flask app still can, because it uses a service account and IAM, which security rules don't apply to. So the only path to your data is code you wrote and checked.

### A6. Create the three service accounts (IAM, part 1)

```bash
gcloud iam service-accounts create plant-swap-web      --display-name="Web app runtime"
gcloud iam service-accounts create plant-swap-build    --display-name="Builds containers on deploy"
gcloud iam service-accounts create plant-swap-deployer --display-name="Deploys the web app"
```

**What these are for:**

| Service account | Its job | Why it's separate |
|---|---|---|
| `plant-swap-web` | The identity the **running app** uses to talk to Firestore. | If the app had a bug, it could only do what this account is allowed to do. |
| `plant-swap-build` | Builds your code into a container during a deploy. | Without it, Google uses a shared default account that often has far more access than needed. |
| `plant-swap-deployer` | **You act as this** when you deploy, instead of using your all-powerful Owner account. | Practice for how teams deploy safely. |

**Check it worked:** `gcloud iam service-accounts list` shows all three.

### A7. Give each account only what it needs (IAM, part 2)

You're running these as yourself (the project **Owner**). This is the last time you need Owner powers for day-to-day work.

```bash
# 1. The running app: read and write Firestore documents.
#    (Part C, exercise 2 swaps this for a tighter custom role you write yourself.)
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${WEB_SA}" --role=roles/datastore.user --condition=None

# 2. The build account: allowed to build and push a Cloud Run container.
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${BUILD_SA}" --role=roles/run.builder --condition=None

# 3. The deployer: deploy from source, and use the APIs.
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${DEPLOYER_SA}" --role=roles/run.sourceDeveloper --condition=None
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${DEPLOYER_SA}" --role=roles/serviceusage.serviceUsageConsumer --condition=None

# 4. The deployer may launch code that runs as the web and build accounts.
#    Note: these are granted ON the service accounts, not on the whole project.
gcloud iam service-accounts add-iam-policy-binding "$WEB_SA" \
  --member="serviceAccount:${DEPLOYER_SA}" --role=roles/iam.serviceAccountUser
gcloud iam service-accounts add-iam-policy-binding "$BUILD_SA" \
  --member="serviceAccount:${DEPLOYER_SA}" --role=roles/iam.serviceAccountUser

# 5. You may act as (impersonate) the deployer.
gcloud iam service-accounts add-iam-policy-binding "$DEPLOYER_SA" \
  --member="user:${ME}" --role=roles/iam.serviceAccountTokenCreator
```

**What just happened, in plain words:**

| Who | Got which role | On what | Means |
|---|---|---|---|
| Web app | Datastore User | Project | Can read and write database documents. Nothing else. |
| Build account | Cloud Run Builder | Project | Can build containers and store them. |
| Deployer | Cloud Run Source Developer, Service Usage Consumer | Project | Can deploy code to Cloud Run. Can't delete the database or change IAM. |
| Deployer | Service Account User | Web and build accounts | Can start things that run as those two accounts, and no others. |
| You | Service Account Token Creator | Deployer account | Can act as the deployer without a key file. |

**Check it worked:** in the console, open **IAM & Admin**, then **IAM**. Tick **Include Google-provided role grants** to also see the accounts Google created for its own services (called *service agents*). Those are normal; leave them alone.

> New grants can take a couple of minutes to apply. If a later step says "permission denied" right after this, wait two minutes and try again.

### A8. Make a home for containers, with automatic cleanup

```bash
gcloud artifacts repositories create cloud-run-source-deploy \
  --location="$REGION" --repository-format=docker \
  --description="Cloud Run source deploys"

cat > /tmp/cleanup.json <<'JSON'
[
  {"name": "keep-newest-2", "action": {"type": "Keep"}, "mostRecentVersions": {"keepCount": 2}},
  {"name": "delete-older",  "action": {"type": "Delete"}, "condition": {"olderThan": "86400s"}}
]
JSON
gcloud artifacts repositories set-cleanup-policies cloud-run-source-deploy \
  --location="$REGION" --policy=/tmp/cleanup.json --no-dry-run
```

**What this does:** every deploy stores a new container image (about 150 to 250 MB). The free allowance is only 0.5 GB, and it's **shared with the photo tagger** because it counts per billing account. This policy keeps the 2 newest images and deletes older ones. Cleanup runs periodically, not instantly, so you might briefly go a little over; that would cost cents and come out of trial credit, not your card.

**Part A is done.** You have a project, a database, Google sign-in, three locked-down service accounts and a container store.

---

## Part B: Build and deploy the app, step by step

Each step adds one feature you can open in the browser and try. The code will live in `plant-swap/web/` next to this README, in the same layout as the photo tagger: `main.py`, `requirements.txt`, `Procfile`, `templates/`, `static/`.

### How you'll deploy (every step uses this)

From the `plant-swap/` folder in Cloud Shell (upload it with the **⋮ More**, then **Upload** menu in Cloud Shell):

```bash
gcloud run deploy plant-swap-web \
  --source web \
  --region "$REGION" \
  --service-account "$WEB_SA" \
  --build-service-account "projects/${PROJECT_ID}/serviceAccounts/${BUILD_SA}" \
  --min-instances 0 --max-instances 2 \
  --set-env-vars "FIREBASE_PROJECT_ID=${PROJECT_ID},FIREBASE_API_KEY=${FIREBASE_API_KEY},PHOTO_BUCKET=${PHOTO_BUCKET}" \
  --set-secrets "GEMINI_API_KEY=gemini-api-key:latest" \
  --impersonate-service-account "$DEPLOYER_SA"
```

Leave out the `--set-secrets` line until you've done [step B7](#b7-what-plant-is-this-gemini), because the secret doesn't exist before then.

**What each part means:**

- `--source web`: "here's my Python folder, please build it." Cloud Build turns it into a container (2 to 4 minutes the first time).
- `--service-account`: the app runs as `plant-swap-web`, so it has only that account's permissions.
- `--build-service-account`: the build runs as `plant-swap-build`, not a broad default account.
- `--min-instances 0`: nothing runs, and nothing is used, while nobody is visiting.
- `--max-instances 2`: at most 2 copies ever run, which limits how fast usage could grow if someone hammered the site.
- `--set-env-vars`: hands the app its settings (the project ID, the Firebase `apiKey` for sign-in, and the photo bucket from B5) instead of writing them into the code. If `PHOTO_BUCKET` is empty, the app simply runs without photos.
- `--set-secrets`: hands the app the Gemini API key from Secret Manager (B7) as the `GEMINI_API_KEY` setting. The key is never written into code or into the deploy command. Without it, the app runs without the AI helper.
- `--impersonate-service-account`: you deploy **as the deployer**, not as Owner. If it says permission denied, that's IAM doing its job; see [Part C, exercise 3](#c3-break-it-on-purpose-and-diagnose-it).

At the end it prints a **Service URL** like `https://plant-swap-web-abc123-uc.a.run.app`.

### B1. Read-only board

**What you'll see:** a page listing a few sample plant swaps, newest first, with a filter for seeds, cuttings or plants.

**Steps:**

1. Add sample listings (as yourself). Run these two commands one at a time, from `~/plant-and-seed-swap`:

   ```bash
   pip install --user google-cloud-firestore
   python3 scripts/seed_sample_listings.py
   ```
   If `pip` says *externally-managed-environment*, use a private Python environment instead:
   ```bash
   python3 -m venv ~/plantswap-venv
   ~/plantswap-venv/bin/pip install google-cloud-firestore
   ~/plantswap-venv/bin/python scripts/seed_sample_listings.py
   ```
2. Deploy with the command above, from the `plant-swap` folder (the one that contains `web/`).
3. **Make the site public.** Cloud Run services are private by default. Run this **as yourself** (Owner), because changing who can reach the site is an IAM change the deployer isn't allowed to make:

   ```bash
   gcloud run services add-iam-policy-binding plant-swap-web --region "$REGION" \
     --member=allUsers --role=roles/run.invoker
   ```

   **What this does:** gives the special principal `allUsers` ("anyone on the internet") permission to open the site. This is the only public grant in the whole project.
4. Open the Service URL. You should see the sample listings.

**You learn:** public vs private Cloud Run, Firestore queries and why they needed the indexes from A4.

### B2. Sign in with Google

**What you'll see:** a **Sign in with Google** button. After signing in, the page shows your name.

**Steps:**

1. In the Firebase console, open **Authentication**, then **Settings**, then **Authorized domains**, click **Add domain**, and paste your Service URL's host (for example `plant-swap-web-abc123-uc.a.run.app`, without `https://`). Without this, Google refuses to show the sign-in popup on your site.
2. **Give the app your Firebase `apiKey`.** From the `firebaseConfig` you saved in A5, copy only the `apiKey` value (it starts with `AIza`). Open `scripts/config.sh` and replace `PASTE-YOUR-apiKey-HERE` with it, or run (with your key):

   ```bash
   sed -i 's/PASTE-YOUR-apiKey-HERE/AIzaYOUR-KEY/' ~/plant-and-seed-swap/scripts/config.sh
   source ~/plant-and-seed-swap/scripts/config.sh
   ```
   Lost it? Firebase console, gear icon, **Project settings**, **Your apps**. The other config values (`authDomain`, `projectId`) are worked out from your project ID, so you don't need them.
3. **Update the code** to the B2 version (re-upload `create_web_files.sh` and run `bash ~/create_web_files.sh`; it replaces the four files).
4. **Deploy again** with the command above. It now includes `--set-env-vars`, which is how the key reaches the app.
5. **Try it:** open the site, click **Sign in with Google**, pick your account. The page should say "Hi, <your name>". In the Firebase console, **Authentication**, then **Users**, you'll now see yourself, and in Firestore a new `users` document.

**How it works:** the browser shows Google's popup, gets an ID token, and sends it with each request. Flask checks it with `firebase_admin.auth.verify_id_token(...)`. If the token is valid, Flask knows exactly who you are. On your first sign-in it creates a `users/{your id}` document.

**You learn:** the difference between **app users** (neighbors, handled by Firebase Auth and your code) and **IAM principals** (you, service accounts). Neighbors never appear in IAM.

### Updating the code for B3 and B4

B3 and B4 ship together. Upload the newest `scripts/create_web_files.sh` to Cloud Shell, run `bash ~/create_web_files.sh` (it ends with "Web files are ready (steps B1 to B4)"), then deploy with the usual command. No new setup, permissions or indexes are needed: the new queries each filter on one field, and Firestore indexes single fields automatically.

### B3. Post a listing

**What you'll see:** once signed in, a **+ Post a swap** button on the board. It opens a form (what it is, kind, description, what you'd like in return, neighborhood). After posting you land on the listing's own page, and it appears at the top of the board.

**How it stays safe and free:**

- Only signed-in users can post; Flask checks the token on every post.
- Each person can post at most **10 listings a day**, and the whole app at most **5,000 writes a day**. Counters live in `usage/{date}`. Past the limit the app says "Try again tomorrow."
- Input is checked on the server (length limits, allowed kinds).

### B4. Make and accept offers

**What you'll see:**
- Each listing has its own page (click its title, or **Make an offer**). Signed-in neighbors see an offer box there; the owner sees a **Withdraw listing** button instead.
- **My swaps** (top right, once signed in) shows offers on your listings with **Accept** and **Decline**, your own listings with their status, and offers you've made.
- After an accept, both people see each other's email on My swaps, and the listing leaves the board.

**Try it with your partner:** one of you posts, the other makes an offer, the first accepts. Each of you should then see the other's email.

**How it works:** accepting runs as a Firestore **transaction**, meaning all of these happen together or none do: the offer becomes `accepted`, the other offers become `declined`, and the listing becomes `traded`. Only the listing's owner can accept, and your Flask code checks that. Once accepted, both people see each other's email.

Rules the server enforces: you can't offer on your own listing, one offer per person per listing, offers only on open listings, only the owner can accept, decline or withdraw. Limit: **30 offers per person a day**.

### B6. Plant family trees 🌱

**The idea:** every cutting or seed packet carries its history. When you receive a plant in a swap and later pass on a cutting from it, your new listing joins the same **plant family**, one generation further down. Each family has a shareable page showing how far it has spread.

**What you'll see:**
- When posting a brand-new plant, an optional **family name** (like "Grandma Rose's Pothos"). Without one, the listing's title is used.
- On **My swaps**, every offer of yours that was accepted gets a **🌱 Pass it on** button. It opens the post form already linked to that plant.
- On a listing's page: "Part of the Grandma Rose's Pothos family · generation 3 · it has grown in 23 homes", with a link to its tree.
- The family page, `/plant/<id>`: homes, generations and neighborhoods reached, the full family tree, and a **Share this plant's story** button (the phone's share sheet, or copy link on a computer). Links pasted into chats show a preview with the plant's name and how many homes it has reached.
- On the board, listings past the first generation show a "🌱 generation N" badge.

**Rules the server enforces:** you can only pass on a plant you actually received (your offer on it was accepted); the new listing inherits the family and gets generation + 1; accepting a swap adds the new home to the family's count. The public tree shows first names only.

**Cost:** a family page reads every listing in the family (up to 200), so it's the most read-heavy page. 50,000 free reads a day still covers hundreds of family-page views a day for families of 100. Sample listings from step B1 have no family, so they can't be passed on, but they still work.

**To put it live:** upload the newest `scripts/create_web_files.sh`, run `bash ~/create_web_files.sh` (it ends with "...plus plant family trees"), and deploy as usual. No new setup, permissions or indexes.

### B5. One photo per listing

**What you'll see:** a **Photo (optional)** field on the post form, photos on the board, on listing pages and in family trees, and the photo in a family page's share preview. Owners of a listing without a photo get an **Add a photo** box on its page.

**Setup, one time (as yourself, the Owner):**

```bash
bash ~/plant-and-seed-swap/scripts/setup_photos.sh
source ~/.bashrc
echo "$PHOTO_BUCKET"     # should print plant-and-seed-swap-listing-photos
```

`create_web_files.sh` puts `setup_photos.sh` in place. It does four things:
1. Creates a **private** bucket `plant-and-seed-swap-listing-photos` in `us-central1`, with public access blocked. Browsers never reach the bucket; the app hands out photos itself.
2. Adds a **lifecycle rule** that deletes photos after 365 days.
3. Grants `plant-swap-web` two roles **on this bucket only**: Storage Object Creator (add photos) and Storage Object Viewer (read them). Not delete, not overwrite: least privilege again.
4. Saves `PHOTO_BUCKET` in `~/.bashrc` for the deploy command.

Then deploy as usual; the deploy command passes `PHOTO_BUCKET` to the app.

**How it works:** the browser sends the photo to the app with the sign-in token. The app checks it really is an image (max 10 MB), turns it upright, **removes camera metadata such as GPS location**, and saves two JPEGs: a ~1200 px "full" and a ~360 px "thumb". One photo per listing, owner only.

**Staying at $0 with photos:**

| Allowance (monthly) | What uses it | Roughly lasts for |
|---|---|---|
| Storage 5 GB (us-central1) | ~150 to 250 KB per photo pair | 20,000+ photos |
| 5,000 Class A operations (writes) | 2 per photo | 2,500 photos a month |
| 50,000 Class B operations (reads) | 1 per photo not already cached | Thumbnails stay in the app's memory and in browsers for a year |
| Cloud Run 1 GiB outbound data | ~20 KB per thumbnail, ~200 KB per full photo | ~2,000 first-time board views a month; repeat visits use the browser cache |

The outbound data is the first limit you'd notice if the board got popular. Past it, the cost is cents per GB, taken from trial credit.

### B7. "What plant is this?" (Gemini)

**What you'll see:** after you pick a photo on the post form, a **✨ What plant is this?** button. Press it and the app guesses the plant's name, sets seed, cutting or plant, writes a title, and adds a one-line care tip to the description. You can edit everything before posting. It needs photos (B5) switched on.

**Why not Vertex AI?** Vertex AI is Google Cloud's AI platform, and its Gemini models have no free allowance. Google's Free Trial page also says the $300 credit can't pay for Gemini on Vertex AI for trials started on or after November 16, 2026, nor for the Gemini API in AI Studio. So we use the **Gemini API's free tier** from Google AI Studio instead. It's the same family of models, called with an API key, with free daily limits.

**0. Get the new code:** upload the latest `scripts/create_web_files.sh` to Cloud Shell and run `bash ~/create_web_files.sh`. It also puts `scripts/setup_ai.sh` in place.

**1. Get a free Gemini API key (2 minutes, in a browser):**
1. Open [aistudio.google.com/apikey](https://aistudio.google.com/apikey) and sign in with your Google account.
2. Click **Create API key**. Let AI Studio create its own new project for the key (often called "Default Gemini Project"). **Don't** pick `plant-and-seed-swap`, and **never link a billing account to that new project.** A project with no billing account can only use the free tier, so nothing can be charged.
3. Copy the key. Treat it like a password: don't paste it in chat or in files.

**2. Store the key in Secret Manager (as yourself, the Owner):**

```bash
bash ~/plant-and-seed-swap/scripts/setup_ai.sh
```

It asks you to paste the key (nothing shows while you paste; that's on purpose). It then:
1. Turns on the Secret Manager API.
2. Saves the key as a secret called `gemini-api-key`. A **secret** is a locked box for passwords and keys. Only accounts with IAM permission on that box can open it.
3. Grants `plant-swap-web` the **Secret Manager Secret Accessor** role **on this one secret only**. You (Owner) can read it too; the deployer and the build account can't, and don't need to. That's least privilege again.

**3. Deploy** with the `--set-secrets` line included. When the app starts, Cloud Run opens the box as `plant-swap-web` and hands the key to the app.

**How it works:** the browser sends the photo to our app (not straight to Google), with the sign-in token. The app checks it's a real image, shrinks it to 768 px and strips camera metadata such as GPS, then asks the `gemini-3.5-flash-lite` model to answer in a fixed JSON shape (name, kind, confidence, title, care tip). It never stores the photo for this. The app cleans up the answer before showing it.

**Privacy note:** on the free tier, Google may use what you send to improve its products. That's why the form says the photo goes to Google's Gemini, and why pressing the button is optional. Don't use it for photos of people or your house number.

**Staying at $0 with the AI helper:**

| Limit | Guard |
|---|---|
| Gemini API free tier (requests per minute and per day, per key's project) | The app allows 20 guesses per person a day and 200 for the whole app (`MAX_AI_PER_DAY`, `MAX_AI_TOTAL_PER_DAY`). If Google's limit is hit anyway, the request is refused (not billed) and the form says to fill it in by hand. Your project's exact limits are on the rate limit page in AI Studio. |
| Secret Manager: 6 active secret versions, 10,000 accesses a month | One secret, one active version (`setup_ai.sh` turns old versions off when you replace the key). The key is read only when an instance starts. |
| Firestore | Each guess adds 1 write to the daily usage counter. |

**If it doesn't work:**
- No button: photos (B5) must be on, and the deploy must include `--set-secrets`.
- "The plant helper couldn't answer right now": look at the logs (`gcloud run services logs read plant-swap-web --region "$REGION" --limit 20`). `API key not valid` means the key was pasted wrong; run `setup_ai.sh` again and redeploy. `429` or `RESOURCE_EXHAUSTED` means the free limit for now; wait a minute or until tomorrow.
- Deploy says permission denied on the secret: the role from `setup_ai.sh` step 3 is missing.

### Data stored (for reference)

| Collection | Fields |
|---|---|
| `users/{uid}` | `displayName`, `email`, `neighborhood`, `createdAt` |
| `listings/{id}` | `photo` (set once a photo is uploaded), `ownerUid`, `ownerName`, `title`, `kind` (seed, cutting, plant), `description`, `wants`, `neighborhood`, `status` (open, traded, withdrawn), `acceptedOfferId`, `plantId`, `plantName`, `parentListingId`, `generation`, `createdAt` |
| `offers/{listingId}__{fromUid}` | `listingId`, `listingTitle`, `ownerUid`, `fromUid`, `fromName`, `message`, `status` (pending, accepted, declined), `createdAt`, `decidedAt` |
| `usage/{YYYY-MM-DD}` | `writes` (app-wide), `ai_total` (app-wide AI guesses), `listings_{uid}`, `offers_{uid}` and `ai_{uid}` (per person) |
| `plants/{plantId}` | `name`, `kind`, `rootListingId`, `startedBy` (first name), `homeUids`, `neighborhoods`, `maxGeneration`, `createdAt` |

Offers are a top-level collection (not under each listing) so "offers I received" and "offers I made" are one simple query each. The document ID combines the listing and the person, which is what makes "one offer per person per listing" automatic.

Nothing is ever deleted by the app. Old listings become `withdrawn` instead. That keeps the IAM role simpler (no delete permission) and avoids Firestore's automatic-delete feature, which has no free allowance.

---

## Part C: IAM practice exercises

These are optional but they're where IAM really sinks in. IAM itself has no charge, so all of these are free.

### C1. Deploy without Owner powers

You already did this in Part B with `--impersonate-service-account`. Try a deploy **without** that flag to compare: it works, because you're Owner. Now you know the difference between "it worked because I'm all-powerful" and "it worked because the deployer has exactly the right roles".

### C2. Write your own role for the web app

Predefined roles like Datastore User contain permissions you don't need, such as deleting documents. Make a custom role with only what the app uses:

```bash
gcloud iam roles create plantSwapFirestore --project="$PROJECT_ID" \
  --title="Plant swap Firestore access" \
  --permissions=datastore.entities.get,datastore.entities.list,datastore.entities.create,datastore.entities.update

gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${WEB_SA}" \
  --role="projects/${PROJECT_ID}/roles/plantSwapFirestore" --condition=None

gcloud projects remove-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${WEB_SA}" --role=roles/datastore.user
```

Use the app for a while. If something fails, open the logs (`gcloud run services logs read plant-swap-web --region "$REGION" --limit 30`) and look for `PERMISSION_DENIED`. The error names the missing permission. Add it to the role with `gcloud iam roles update plantSwapFirestore --project="$PROJECT_ID" --add-permissions=THE.PERMISSION`. That loop is exactly how least privilege is done in real projects.

### C3. Break it on purpose, and diagnose it

1. Remove the deployer's ability to act as the web account:

   ```bash
   gcloud iam service-accounts remove-iam-policy-binding "$WEB_SA" \
     --member="serviceAccount:${DEPLOYER_SA}" --role=roles/iam.serviceAccountUser
   ```
2. Deploy (Part B command). It fails with a permission error naming `iam.serviceAccounts.actAs`.
3. Ask Google why:

   ```bash
   gcloud policy-intelligence troubleshoot-policy iam \
     "//iam.googleapis.com/projects/${PROJECT_ID}/serviceAccounts/${WEB_SA}" \
     --principal-email="$DEPLOYER_SA" --permission=iam.serviceAccounts.actAs
   ```
   Or use the console: **IAM & Admin**, then **Policy Troubleshooter**.
4. Put the binding back (the command from A7, step 4).

### C4. Invite a friend for one week

Give a second Google account read-only access to Cloud Run and logs that expires by itself:

```bash
FRIEND="friend@gmail.com"   # change this
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="user:${FRIEND}" --role=roles/run.viewer \
  --condition="expression=request.time < timestamp('$(date -u -d '+7 days' +%Y-%m-%dT%H:%M:%SZ)'),title=expires-in-7-days"
```

Have them open the console. They can see the service but not change it, and after 7 days they can't see it at all.

**You learn:** IAM **conditions**. Note that we used a predefined role (Cloud Run Viewer), because conditions can't be put on the basic roles (Owner, Editor, Viewer).

### C5. Read the audit trail

In the console, open **Logging**, then **Logs Explorer**, and run this query:

```
protoPayload.methodName="SetIamPolicy"
```

You'll see every IAM change you made in this guide: who, what and when. These "Admin Activity" audit logs are always on and free.

---

## Part D: The React site on Cloudflare

The Flask app keeps doing all the real work (sign-in checks, Firestore, photos, Gemini). Part D puts a React + TypeScript site in front of it, on Cloudflare's free plan. The code is in `frontend/`; the reasons are in [decision 13](ARCHITECTURE_DECISIONS.md#13-react--typescript-front-end-on-cloudflare-flask-api-stays-on-cloud-run-2027-01-01); the API it calls is in [API.md](API.md).

```
browser ──▶ Cloudflare Worker  ──(React files, free and unlimited)
                 │  /api/*, /photo/*  ──▶ Flask on Cloud Run ──▶ Firestore, Storage, Gemini
                 └  /plant/*  adds share-preview tags, then the React page
```

### D1. Deploy the new API first

The React site needs the read APIs (`/api/config`, `/api/listings`, ...). Push `web/` to `main` (the **deploy** workflow runs), or deploy from Cloud Shell as usual. Check it:

```bash
URL=$(gcloud run services describe plant-swap-web --region "$REGION" --format 'value(status.url)')
curl -s "$URL/api/config"
```

You should see your Firebase `projectId`. Keep `$URL`: it's your **API_ORIGIN**.

### D2. Make a free Cloudflare account and connect the repo

You'll deploy as a **Worker** (a small program) that both serves the React files and forwards API calls. Cloudflare reads how to do this from `frontend/wrangler.jsonc`, which is already in the repo.

1. Sign up at [dash.cloudflare.com](https://dash.cloudflare.com/sign-up) (free plan; no card needed).
2. **Workers & Pages > Create > Workers**, and choose to **import / connect a Git repository**. Pick `anubees/plant-and-seed-swap`.
3. In the build settings, set:
   - **Root directory:** `frontend`
   - **Build command:** `npm run build`
   - **Deploy command:** `npx wrangler deploy`
   There's no "output directory" box in the Worker flow; `wrangler.jsonc` already points at the built `dist/` folder. (Pointing a plain static host at the source folder is what caused the earlier "MIME type" error, which is why we let the Worker build handle it.)
4. Save and deploy.

`wrangler.jsonc` tells the Worker to serve the files in `dist/`, send `/api` and `/photo` to Cloud Run, and add share previews to `/plant` pages, so the browser only ever talks to one site. The `.assetsignore` file keeps the Worker's own build files from being served to the public.

### D3. Give it your API address

The site needs to know where the Flask API is. In the Worker setup, that's the `API_ORIGIN` value in `frontend/wrangler.jsonc` (under `vars`). Edit that line, replacing the placeholder with your Cloud Run URL from D1 (no slash at the end), then commit and push:

```
"vars": { "API_ORIGIN": "https://plant-swap-web-XXXX-uc.a.run.app" }
```

Keep it in the file, not only in the dashboard: on a Worker, `wrangler.jsonc` wins on every deploy and would overwrite a value you typed in the dashboard. `API_ORIGIN` isn't a secret (it only names your public service), so committing it is fine.

### D4. It deploys on every push

The Worker rebuilds and deploys whenever `main` changes. Your address looks like `https://plant-and-seed-swap.YOUR-SUBDOMAIN.workers.dev`, and you can add a custom domain (like plantbarter.com) under the Worker's **Settings > Domains & Routes**. Pull requests can get their own preview address.

### D5. Try it

Open your site. Sign in, post a listing with a photo, try ✨ What plant is this?, make an offer from your partner's account, accept it, and pass it on. Share a family page link in a chat app to see the preview.

**Working on the React code:** in `frontend/`, run `npm install`, then `API_ORIGIN="$URL" npm run dev` and open the address it prints. Vite reloads the page as you edit. `npm run preview` runs the real Worker locally.

**Staying at $0 on Cloudflare:**

| Free allowance | What uses it | Guard |
|---|---|---|
| Static files: unlimited | The React app's HTML, JS, CSS | |
| Worker: 100,000 requests a day | Only `/api`, `/photo`, `/plant` and page loads run the Worker (`run_worker_first` in `wrangler.jsonc`); static files don't count | Past the limit Cloudflare errors; the free plan never bills |
| Cloudflare cache | Photos | Repeat photo views don't reach Cloud Run at all |

The old Cloud Run address keeps working too (the server-rendered pages), which is handy while you compare.

---

## Why this costs $0

### Layer 1: the Free Trial can't charge your card

- You get **$300 of credit for 90 days**. You aren't billed during the trial.
- Real charges only become possible if **you click Upgrade**. If you don't, the account simply closes when the credit runs out or 90 days pass. Resources stop, and they're deleted after a 30-day grace period.
- So the risk to your actual money is $0. Everything below is about also **not using the $300 credit**.

### Layer 2: every service stays inside its always-free allowance

Free allowances apply during the trial too, and usage inside them doesn't even touch the credit.

| Service | Free allowance (monthly unless noted) | Counted per | This app's expected use | Price past the free amount |
|---|---|---|---|---|
| **Google sign-in** (Identity Platform) | **50,000 monthly active users** | Project | A few dozen neighbors | $0.0055 per user from 50k to 100k |
| Phone (SMS) sign-in | First 10 SMS a day not billed | Project | **Turned off** | About $0.01 per SMS in the US |
| **Cloud Run** | 2M requests, 180,000 vCPU-seconds, 360,000 GiB-seconds | Billing account (shared with photo tagger) | Thousands of requests | $0.40 per million requests |
| Cloud Run outbound data | 1 GiB from North America | Billing account | Small text pages | Per GB |
| **Firestore** (Standard, `(default)` database) | 1 GiB stored, **50,000 reads, 20,000 writes, 20,000 deletes a day** | Project | Hundreds of reads a day | $0.03 per 100k reads, $0.09 per 100k writes |
| **Cloud Build** | 2,500 build-minutes | Billing account | 2 to 4 minutes per deploy | Per minute |
| **Artifact Registry** | 0.5 GB stored | Billing account (shared) | 2 images kept | About $0.10 per GB a month |
| Cloud Logging | 50 GiB | Project | Tiny | |
| Cloud Storage (optional B5) | 5 GB, **only in us-central1, us-east1, us-west1** | Billing account (shared) | Under 100 MB | Per GB |
| Secret Manager (B7) | 6 active secret versions, 10,000 access operations | Billing account | 1 secret version, a few reads | Per version and per 10k accesses |
| Gemini API free tier (B7) | Free daily limits per model | The key's own project, which has **no billing account** | Up to 200 guesses a day (app cap) | None: without billing, requests past the limit are refused, not charged |
| IAM, Cloud Shell, enabling APIs, Firestore indexes | Free | | | |

**What the Firestore numbers mean:** one board page reads about 20 documents, so 50,000 reads a day is roughly **2,500 page views a day**. You'd need about 20,000 posts, offers and sign-ins in one day to reach the write limit, and the app stops itself at 5,000.

### What could start costing something, and the guard for each

| Risk | Guard |
|---|---|
| A bot hammering the public website | Max 2 instances; browsing is paged (20 per page); every write needs sign-in; daily caps in code; the $1 budget emails you. |
| Too many database writes | Per-person caps (10 posts, 30 offers a day) and an app-wide cap of 5,000 writes a day. |
| Turning on phone sign-in | Only Google sign-in is enabled (A5). |
| Container images piling up | Cleanup policy keeps 2 per service (A8). The 0.5 GB is shared with the photo tagger. |
| A second database or the Enterprise edition | Only `(default)` Standard is created (A4). |
| Firestore automatic deletes, backups, point-in-time recovery | Not used; these have no free allowance. |
| Storage in the wrong region | Everything uses `us-central1`. |
| Gemini API charges | The key lives in a project with no billing account, so only the free tier exists; app caps of 20 per person and 200 a day. Not Vertex AI, which has no free tier. |
| Things left running | `--min-instances 0`; delete the project when done. |

### The one catch: after 90 days

The trial ends after 90 days even if you never touch the credit, and the app stops. To keep it running you'd have to upgrade to a paid account. Usage would most likely still be $0, but from then on a mistake *could* reach your card. For a learning project, the simple choice is to let it stop, or delete the project.

---

## Working with a partner

Each person uses their **own** Google account. Nobody shares a password, and the audit logs (Part C, C5) show who did what.

The project owner runs this once, after A1:

```bash
PARTNER="partner@gmail.com"   # change this
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="user:${PARTNER}" --role=roles/owner --condition=None
gcloud iam service-accounts add-iam-policy-binding "$DEPLOYER_SA" \
  --member="user:${PARTNER}" --role=roles/iam.serviceAccountTokenCreator
```

The first grant lets them do everything in the project (use `roles/editor` if they shouldn't change permissions). The second lets them deploy as the deployer, like you do in Part B. The partner then opens Cloud Shell signed in as themselves and follows the "make it stick" step in A0. Billing stays on the owner's Free Trial.

## Clean up when you're done

```bash
gcloud projects delete "$PROJECT_ID"
```

This shuts down everything in the project at once: the website, database, service accounts and images. The project stays restorable for 30 days (`gcloud projects undelete "$PROJECT_ID"`), then it's gone for good. This is the cleanest teardown, and the main reason this app has its own project.

Also delete the `plant-swap-alert` budget in **Billing**, then **Budgets & alerts**, if you no longer want the emails.

---

## Decisions and guesses

Decided:
- Python and Flask, like the photo tagger (2026-12-19).
- Region `us-central1`.
- A separate GCP project, ID and name `plant-and-seed-swap` (2026-12-20).

Still guesses (say if you'd like them changed):
- Anyone can browse; posting and offers need sign-in.
- People contact each other by email after an accepted offer, not by in-app chat.
- Photos (B5) are left out at first.

---

## Sources

Checked on 2026-12-19.

- [Free Google Cloud features and trial offer](https://docs.cloud.google.com/free/docs/free-cloud-features): trial terms and the free allowances for Cloud Run, Firestore, Storage, Cloud Build, Artifact Registry and Logging.
- [Gemini API billing](https://ai.google.dev/gemini-api/docs/billing) and [pricing](https://ai.google.dev/gemini-api/docs/pricing) (checked 2026-12-25): free tier for projects without billing; trial credit can't pay for the Gemini API; `gemini-3.5-flash-lite` is free and reads images; free-tier content may be used to improve Google's products.
- [Identity Platform pricing](https://cloud.google.com/identity-platform/pricing): 50,000 monthly active users free, SMS pricing, what counts as an active user.
- [Identity Platform vs Firebase Authentication](https://docs.cloud.google.com/identity-platform/docs/product-comparison).
- [Firebase Authentication limits](https://firebase.google.com/docs/auth/limits).
- [Firestore pricing](https://cloud.google.com/firestore/pricing): daily free quota, one free database per project.
- [Cloud Run pricing](https://cloud.google.com/run/pricing): free tier per billing account, and Cloud Build and Artifact Registry billed separately.
- [Deploy to Cloud Run from source](https://docs.cloud.google.com/run/docs/deploying-source-code): deployer roles (Cloud Run Source Developer, Service Usage Consumer, Service Account User) and Cloud Run Builder for the build account.
- [Cloud Run build service account](https://docs.cloud.google.com/run/docs/configuring/services/build-service-account): the `--build-service-account` flag.
