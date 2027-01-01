# Terms explained

Every term used in this project so far, plus a few closely related ones you'll run into. Plain language first, the technical detail second.

Related files: [README.md](README.md) (the step-by-step guide) and [ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md) (why things are built this way).

**Jump to:** [Google Cloud basics](#google-cloud-basics) · [Billing and cost](#billing-and-cost) · [Running the app](#running-the-app) · [Data and databases](#data-and-databases) · [Sign-in and identity](#sign-in-and-identity) · [IAM (permissions)](#iam-permissions) · [Web and networking](#web-and-networking) · [Code and tools](#code-and-tools) · [Photo tagger terms](#photo-tagger-terms) · [Future milestone terms](#future-milestone-terms)

---

## Google Cloud basics

| Term | What it means |
|---|---|
| **Google Cloud (GCP)** | Google's collection of rentable computing services: servers, databases, storage, AI and more. "GCP" stands for Google Cloud Platform. |
| **Console** | The Google Cloud website, [console.cloud.google.com](https://console.cloud.google.com), where you click through settings. Firebase has its own console too. |
| **Project** | A container for one app's resources, permissions and settings. Ours is `plant-and-seed-swap`. Deleting a project deletes everything in it. |
| **Project ID** | The permanent, globally unique name of a project, like `plant-and-seed-swap`. It can't be changed or ever reused. |
| **Project name** | A friendly label for a project. It can be changed any time and doesn't have to be unique. |
| **Project number** | A number Google gives each project (like `258561705848`). Some Google-made accounts use it in their names. |
| **Resource** | Anything you create in a project: a database, a Cloud Run service, a service account, a bucket. |
| **API** | "Application Programming Interface". In GCP, each product is an API you switch on per project (for example `run.googleapis.com`). Switching one on is free. |
| **Enable an API** | Turning a product on for your project (`gcloud services enable …`). Until you do, the product refuses requests. |
| **Region** | A geographic area with Google data centers, like `us-central1` (Iowa). It decides where your resources physically live, not who can use them. |
| **Zone** | One separate data center inside a region, like `us-central1-a`. Services such as Cloud Run spread across zones for you, so one zone failing doesn't take the app down. |
| **Multi-region** | A location that spans several regions (like `nam5` for Firestore). More resilient, sometimes pricier. We don't use one. |
| **Tier 1 / Tier 2 region** | Cloud Run's price groups. Tier 1 regions (including `us-central1`) are cheaper. |
| **Managed service** | Google runs the servers, patching and scaling; you just use the product. Cloud Run and Firestore are managed. |
| **Serverless** | You don't manage any servers at all, and you pay only while your code is actually doing work. Cloud Run is serverless. |

## Billing and cost

| Term | What it means |
|---|---|
| **Billing account** | Where usage costs are charged. One billing account can pay for many projects. Yours is the Free Trial account. |
| **Billing account ID** | The ID of a billing account, like `XXXXXX-XXXXXX-XXXXXX`. It's an identifier, not a password. |
| **Linking billing** | Connecting a project to a billing account. Most products need it even when usage is free. |
| **Free Trial** | $300 of credit for 90 days for new users. It never charges your card unless you click **Upgrade**. |
| **Credit** | Prepaid money from the trial that pays for usage beyond the free allowances. |
| **Upgrade (paid account)** | Converting the trial to a normal paid account. Only after this can real charges reach your card. |
| **Free Tier** | Monthly allowances that are always free, with no end date, like 2 million Cloud Run requests a month. They apply during and after the trial. |
| **Free quota** | Another name for a free allowance, often counted per day (Firestore: 50,000 reads a day). |
| **Per billing account vs per project** | Some free allowances are shared by all your projects on one billing account (Cloud Run, Cloud Build, Artifact Registry, Storage). Others are per project (Firestore, sign-in). |
| **Budget / budget alert** | A spending threshold that emails you when reached. It only warns; it never stops anything. |
| **SKU** | "Stock Keeping Unit": one billable line item, like "Firestore document reads". Billing reports can be grouped by SKU. |
| **Pay-as-you-go** | You pay for exactly what you use, with no monthly fee. Most GCP products work this way. |
| **Spark plan / Blaze plan** | Firebase's names for its free plan (Spark) and its pay-as-you-go plan (Blaze). A project linked to a billing account counts as Blaze. |
| **MAU (monthly active user)** | Anyone who signs in at least once in a month. Sign-in is free up to 50,000 MAU. |
| **Egress (outbound data)** | Data sent out of Google to the internet, like web pages to a browser. Small free allowances apply. |

## Running the app

| Term | What it means |
|---|---|
| **Cloud Run** | Runs your web app in containers. It starts copies when people visit and scales down to zero when nobody does. |
| **Service (Cloud Run)** | One deployed web app on Cloud Run, like `plant-swap-web`. It gets its own URL. |
| **Revision** | A frozen version of a service. Each deploy creates a new revision, and traffic moves to it. You can roll back to an older one. |
| **Instance** | One running copy of your app. Cloud Run adds instances under load and removes them when idle. |
| **Min / max instances** | Limits on how many copies run. `--min-instances 0` means nothing runs while idle; `--max-instances 2` caps it at 2 copies. |
| **Scale to zero** | No instances run when there's no traffic, so idle time costs nothing. The first visit after idle is a little slower (a *cold start*). |
| **Cold start** | The extra second or two it takes to start an instance when none is running. |
| **Concurrency** | How many requests one instance handles at the same time (Cloud Run's default is 80). |
| **vCPU-second / GiB-second** | How Cloud Run measures use: one virtual CPU for one second, or one GiB of memory for one second. Free allowances are counted in these. |
| **Request** | One visit to a URL, like loading the board page. |
| **Container** | A packaged bundle of your code plus everything it needs to run (Python, libraries). Runs the same anywhere. |
| **Container image** | The saved, ready-to-run file a container starts from. Each deploy makes a new image. |
| **Docker** | The most common container format and toolset. Cloud Run runs Docker-style images. |
| **Dockerfile** | A recipe for building a container image. We don't need one, because buildpacks write the recipe for us. |
| **Buildpacks** | Google's tool that looks at your code (sees `requirements.txt`, so it's Python), and builds a container image without a Dockerfile. |
| **Deploy** | Putting a new version of your code live. For us: `gcloud run deploy … --source web`. |
| **Source deploy** | Deploying from your code folder (`--source`), so Google builds the image for you. |
| **Cloud Build** | The Google service that does the building during a source deploy. Free up to 2,500 build-minutes a month. |
| **Build service account** | The identity Cloud Build uses while building. We use our own, `plant-swap-build`, instead of a broad default one. |
| **Artifact Registry** | Where built container images are stored. Our repository is `cloud-run-source-deploy`. Free up to 0.5 GB. |
| **Repository (Artifact Registry)** | A folder in Artifact Registry that holds images. |
| **Cleanup policy** | A rule that automatically deletes old images (we keep the newest 2), so storage stays under the free limit. |
| **Environment variable** | A named setting passed to the app at runtime (like the Firebase config), instead of hard-coding it. |
| **Logs / Cloud Logging** | Text output from your app and from Google's services. Read them in Logs Explorer or with `gcloud run services logs read`. |
| **Logs Explorer** | The console page for searching logs. |
| **Cloud Monitoring** | Graphs and alerts for how your services are doing (requests, errors, latency). |
| **App Engine** | Google's older app-hosting service. Cloud Run mostly replaces it for new apps. |
| **Compute Engine / VM** | Rentable virtual machines (servers) that run all the time. Not used here, because they cost money while idle. |
| **Cloud Run functions** | Single functions deployed on Cloud Run, triggered by events or URLs. Formerly "Cloud Functions". The photo tagger uses one. |

## Data and databases

| Term | What it means |
|---|---|
| **Database** | Where an app stores its information so it's still there tomorrow. |
| **Firestore** | Google's serverless document database. Our app stores listings, offers and users in it. |
| **Native mode** | The current way of using Firestore (as opposed to the older *Datastore mode*). |
| **Standard / Enterprise edition** | Firestore's two editions. Only Standard has the free allowance. We use Standard. |
| **(default) database** | The first Firestore database in a project, literally named `(default)`. Only this one gets free quota. |
| **Document** | One record in Firestore, made of named fields, a bit like a small JSON object. One listing is one document. |
| **Field** | One named value in a document, like `title` or `status`. |
| **Collection** | A group of documents of the same kind, like `listings`. |
| **Subcollection** | A collection inside a document, like `listings/{id}/offers`. |
| **Document ID** | The unique name of a document within its collection. |
| **Query** | A request for documents that match conditions, like "open listings, newest first". |
| **Index** | A pre-sorted lookup that makes a query fast. Single-field indexes are automatic. |
| **Composite index** | An index on several fields together, needed for queries that filter and sort on different fields. We created two in step A4. |
| **Read / write / delete (operation)** | Firestore counts each document read, written or deleted. The free quota is 50,000 reads and 20,000 writes and deletes a day. |
| **Transaction** | A group of database changes that all happen or none happen. Accepting an offer uses one. |
| **Pagination** | Showing results a page at a time (20 listings per page) instead of all at once, which saves reads. |
| **Security rules** | Firestore's rules for what *browsers* (Firebase client code) may read or write. Ours deny everything, because only the server touches the data. Rules don't apply to service accounts. |
| **TTL (time to live)** | Automatic deletion of documents after a set time. Not used, because it has no free allowance. |
| **PITR (point-in-time recovery)** | Restoring a database to an earlier moment. Not used; no free allowance. |
| **NoSQL** | Databases that don't use tables and SQL, like Firestore. |
| **Relational database / SQL** | Databases with tables, rows and joins, queried with SQL (Structured Query Language). Cloud SQL is Google's. |
| **Join** | Combining data from two tables in one SQL query. Firestore doesn't have joins. |
| **Cloud SQL** | Google's managed PostgreSQL, MySQL and SQL Server. No always-free tier. |
| **PostgreSQL / MySQL** | Popular open-source relational databases. |
| **AlloyDB** | Google's high-performance PostgreSQL-compatible database. |
| **Spanner** | Google's globally distributed SQL database for huge scale. |
| **Bigtable** | Google's very large, fast key-value database. |
| **BigQuery** | Google's data warehouse, for analyzing large amounts of data with SQL. |
| **Memorystore (Redis, Valkey)** | Google's managed in-memory cache. |
| **Firebase Realtime Database** | Firebase's older database: one big JSON tree that syncs live. |
| **Cache** | A fast, temporary copy of data to avoid fetching it again. |
| **Cloud Storage** | Google's file storage ("object storage"), for photos and other files. Free up to 5 GB only in `us-central1`, `us-east1` and `us-west1`. |
| **Bucket** | A top-level container for files in Cloud Storage. Bucket names are globally unique. |
| **Object** | One file stored in a bucket. |
| **Lifecycle rule** | A rule that automatically deletes or moves files in a bucket after a set age. |
| **Sample / seed data** | Made-up records added so an empty app has something to show. Our `seed_sample_listings.py` adds five. |

## Sign-in and identity

| Term | What it means |
|---|---|
| **Authentication (authn)** | Proving *who* someone is. Signing in with Google is authentication. |
| **Authorization (authz)** | Deciding *what* someone is allowed to do. IAM authorizes access to GCP; our Flask code authorizes app actions. |
| **Firebase** | Google's app-building toolkit, on top of a GCP project. We use it for sign-in. |
| **Firebase console** | Firebase's website, [console.firebase.google.com](https://console.firebase.google.com). |
| **Firebase project** | A GCP project with Firebase added. Same project, same ID. |
| **Firebase Authentication** | Firebase's sign-in product. With Identity Platform it's the same engine. |
| **Identity Platform** | The Google Cloud name for the sign-in engine. Its API is `identitytoolkit.googleapis.com`. |
| **Identity Toolkit** | The old name of Identity Platform, which is why its API has that name. |
| **Firebase Management API** | `firebase.googleapis.com`: lets Firebase manage the project (add Firebase, register apps). Only used during setup. |
| **Sign-in provider** | A way to sign in: Google, email and password, phone, and so on. We only enable Google. |
| **Google sign-in** | Signing in with an existing Google account. |
| **OAuth** | The standard that lets "Sign in with Google" work without your app ever seeing the user's password. |
| **OAuth client / consent screen** | The registration that tells Google about your app, and the screen users see when they sign in. The Firebase console creates these for you. |
| **Web app (Firebase)** | A registration that gives your website the `firebaseConfig` it needs for sign-in. |
| **firebaseConfig** | The small settings block (`apiKey`, `authDomain`, `projectId` …) the sign-in page uses. Not a secret. |
| **apiKey (Firebase)** | Identifies your Firebase project to Google. Meant to be public; it doesn't grant access to data. |
| **authDomain** | The domain shown in the sign-in popup, like `plant-and-seed-swap.firebaseapp.com`. |
| **Authorized domains** | The website addresses allowed to show your sign-in popup. You add the Cloud Run URL here in step B2. |
| **Popup / redirect sign-in** | Two ways to show Google sign-in: a popup window, or sending the whole page to Google and back. We use the popup. |
| **ID token** | A short-lived, signed note from Firebase saying "this user is Dana, uid abc123". The browser sends it with each request. |
| **Token verification** | The server checking an ID token's signature and expiry (`verify_id_token`), so it can trust who the user is. |
| **UID** | Firebase's unique ID for each user. Our documents use it as `ownerUid` and `fromUid`. |
| **App user vs IAM principal** | Neighbors who sign in are *app users*; our code decides what they can do. They never appear in IAM. |
| **Firebase Admin SDK** | The server-side Firebase library. We use it to verify ID tokens. |
| **SMS / phone sign-in** | Signing in with a texted code. Billed per message, so we leave it off. |
| **SAML / OIDC** | Enterprise sign-in standards (company logins). Not used. |
| **MFA (multi-factor authentication)** | Requiring a second proof, like a code, when signing in. |

## IAM (permissions)

| Term | What it means |
|---|---|
| **IAM** | Identity and Access Management: the rules for **who** can do **what** on **which** resource in GCP. |
| **Principal** | The "who": a Google account, a service account, a group, or `allUsers`. |
| **Google account / user** | A person's login, like a Gmail address. In IAM it's written `user:name@gmail.com`. |
| **Service account** | An account for a program, not a person. Written like `plant-swap-web@plant-and-seed-swap.iam.gserviceaccount.com`. |
| **Our three service accounts** | `plant-swap-web` (the running app), `plant-swap-build` (builds images), `plant-swap-deployer` (deploys). |
| **Runtime service account / service identity** | The service account a Cloud Run service runs as (`--service-account`). |
| **Service agent** | A service account that Google creates and manages for its own products in your project. Leave them alone. |
| **Compute Engine default service account** | An account Google creates automatically and often uses by default. It can have broad access, which is why we use our own accounts. |
| **allUsers** | A special principal meaning "anyone on the internet". We give it Cloud Run Invoker to make the site public. |
| **Permission** | One specific action, like `datastore.entities.get` or `run.services.create`. |
| **Role** | A named bundle of permissions, like `roles/run.admin`. You grant roles, not single permissions. |
| **Basic roles** | The old broad roles: Owner, Editor, Viewer. Too powerful for most uses, and they can't have conditions. |
| **Predefined roles** | Google-made roles for specific products, like Cloud Run Viewer or Datastore User. |
| **Custom role** | A role you create with exactly the permissions you choose. Part C, exercise C2. |
| **Binding (role binding)** | One grant: principal + role (+ optional condition), attached to a resource. |
| **IAM policy (allow policy)** | The full list of bindings on a resource. |
| **Resource-level grant** | Granting a role on one specific thing (a service account, a repository) instead of the whole project. Narrower and safer. |
| **Least privilege** | Giving each identity only the permissions it needs, nothing more. |
| **Inheritance** | A grant on a project applies to everything inside it. |
| **Owner** | Full control of a project, including changing IAM. You are Owner of `plant-and-seed-swap`. |
| **Editor / Viewer** | Basic roles: change almost everything (Editor) or read almost everything (Viewer). |
| **Datastore User** | Lets the app read and write Firestore documents. |
| **Cloud Run Admin / Invoker / Viewer** | Manage Cloud Run services / call (open) a service / see services. |
| **Cloud Run Source Developer** | Lets the deployer deploy from source code. |
| **Cloud Run Builder** | Lets the build account build and store images for Cloud Run. |
| **Service Usage Consumer** | Lets an account use the project's enabled APIs. |
| **Service Account User** | Lets one identity launch things that *run as* a service account (the `actAs` permission). |
| **Service Account Token Creator** | Lets you impersonate a service account. |
| **actAs** | The permission (`iam.serviceAccounts.actAs`) to attach a service account to something you deploy. |
| **Impersonation** | Temporarily acting as a service account (`--impersonate-service-account`), without any key file. |
| **Service account key** | A downloadable password file for a service account. Risky if leaked; we never create one. |
| **Application Default Credentials (ADC)** | How Google libraries find credentials automatically: the service account on Cloud Run, or your login in Cloud Shell. |
| **IAM condition** | A rule that limits when a binding applies, like "only until next Sunday". Part C, exercise C4. |
| **Policy Troubleshooter** | A Google tool that explains why someone does or doesn't have a permission. Part C, exercise C3. |
| **PERMISSION_DENIED / 403** | The error you get when IAM blocks an action. It usually names the missing permission. |
| **Audit logs** | Records of who did what. *Admin Activity* logs (like IAM changes) are always on and free. |
| **IAM propagation** | New grants can take a couple of minutes to take effect. |
| **Organization / org policy** | A company-level layer above projects, with policies for all of them. Personal accounts like ours don't have one. |

## Web and networking

| Term | What it means |
|---|---|
| **URL** | A web address, like `https://plant-swap-web-….run.app`. |
| **Domain / host** | The name part of a URL, like `plant-swap-web-….run.app`, without `https://`. |
| **`run.app`** | The domain Google gives Cloud Run services by default. |
| **Custom domain** | Your own web address (like `plantswap.example`) pointed at the app. Not used yet. |
| **HTTPS** | Encrypted web traffic. Cloud Run provides it automatically. |
| **Public vs private service** | Public: anyone can open it (`allUsers` has Invoker). Private: only principals with Invoker can. |
| **Proxy (`gcloud run services proxy`)** | Opens a private Cloud Run service on your own machine, signed in as you. The photo tagger uses this. |
| **Latency** | The delay for a request to travel and get a reply. Iowa to New York adds about 30 to 40 ms. |
| **Rate limit / cap** | A maximum number of actions in a time window. The app caps posts and offers per person per day. |
| **Bot** | An automated program visiting a site. Max instances and daily caps protect against them. |

## Code and tools

| Term | What it means |
|---|---|
| **Cloud Shell** | A free Linux terminal in your browser with Google Cloud tools installed. Every command in the guide runs there. |
| **Cloud Shell Editor** | A code editor built into Cloud Shell. |
| **Terminal / shell / command line** | A text window where you type commands. |
| **bash** | The shell program Cloud Shell uses. Our `.sh` scripts are bash scripts. |
| **gcloud** | Google Cloud's command-line tool, like `gcloud run deploy`. |
| **Firebase CLI (`firebase`)** | Firebase's command-line tool, for example `firebase deploy --only firestore:rules`. Separate from gcloud. |
| **npm** | Node.js's package installer, used here only to install the Firebase CLI. |
| **Environment variable (shell)** | A named value in your terminal, like `$PROJECT_ID`, set by `export`. Forgotten when Cloud Shell restarts unless saved. |
| **`config.sh`** | Our file of shared settings (project ID, region, account names). |
| **`source`** | Loads a file's settings into the current terminal: `source scripts/config.sh`. |
| **`~/.bashrc`** | A file that runs every time a terminal opens. We add `source …config.sh` to it so settings load automatically. |
| **`firebase.json` / `.firebaserc`** | Firebase CLI settings: which rules file to deploy, and which project to use. |
| **`firestore.rules`** | The file holding our deny-all Firestore security rules. |
| **Python** | The programming language the app is written in (version 3.13). |
| **Flask** | A small Python web framework. It maps URLs to Python functions. |
| **Route** | One URL path the app handles, like `/` or `/listing/<id>`. |
| **Template / Jinja** | An HTML file with placeholders that Flask fills in (`templates/index.html`). Jinja is the template language. |
| **gunicorn** | The production web server that runs the Flask app inside the container. |
| **Procfile** | A one-line file telling the buildpack how to start the app (with gunicorn). |
| **`requirements.txt`** | The list of Python libraries the app needs. |
| **`pip`** | Python's package installer. |
| **Library / SDK** | Reusable code you install. SDK means "software development kit", like the Firebase Admin SDK. |
| **Client library** | Google's library for calling a product from code, like `google-cloud-firestore`. |
| **JavaScript (in the browser)** | The code that runs in the web page. We use a little for the Google sign-in popup. |
| **Node.js / TypeScript** | JavaScript on the server, and JavaScript with types. Considered, but we chose Python. |
| **Express / Hono** | Web frameworks for Node.js (the Node.js versions of Flask). |
| **JSON** | A common text format for data, like `{"title": "Mint"}`. |
| **Idempotent** | Safe to run twice with the same result. Our seed script is idempotent. |
| **Markdown (`.md`)** | The simple text format these docs are written in. |
| **Git / GitHub** | Version control (Git) and a website for hosting code (GitHub). Not used yet. |

## Photo tagger terms

Terms from the photo tagger project in `photo-tagger/` that you'll see mentioned.

| Term | What it means |
|---|---|
| **Vision API** | A Google AI service that looks at an image and returns labels like "dog" or "beach". 1,000 free units a month. |
| **Label / tag** | A word Vision found in a photo, with a confidence score. |
| **Eventarc** | Routes events (like "a file was uploaded") to a service that should react. |
| **Event / trigger** | Something that happened (an upload), and the rule that starts code when it does. |
| **Event-driven design** | Parts of the app react to events instead of calling each other directly. |
| **Pub/Sub** | Google's messaging service. Eventarc uses it behind the scenes. |
| **Object finalized** | The Cloud Storage event that fires when an upload finishes. |
| **Uniform bucket-level access / public access prevention** | Bucket settings that keep files private and controlled only by IAM. |

## AI helper terms (step B7)

| Term | What it means |
|---|---|
| **Google AI Studio** | Google's website for trying Gemini models and creating Gemini API keys. Separate from Google Cloud billing. |
| **Gemini API** | The web API for calling Gemini models with an API key. Has a free tier with daily limits. |
| **Free tier (Gemini API)** | Free use of some models for projects without a billing account, with request limits. Google may use free-tier content to improve its products. |
| **Rate limit** | The most requests allowed per minute or per day. Past it, the API answers "429 / RESOURCE_EXHAUSTED" instead of charging you. |
| **`gemini-3.5-flash-lite`** | The small, fast Gemini model this app uses. It can read images and is on the free tier. |
| **Secret Manager** | Google Cloud's locked storage for passwords and API keys. IAM decides who can read each secret. |
| **Secret / secret version** | A secret is the named box (`gemini-api-key`); each value you put in it is a version. `latest` means the newest one. |
| **Secret Manager Secret Accessor** | The IAM role that lets an account read a secret's value. Granted to `plant-swap-web` on one secret only. |
| **`--set-secrets`** | The Cloud Run deploy option that hands a secret to the app as a setting (an environment variable). |
| **Structured output** | Asking the model to answer in a fixed JSON shape, so the app doesn't have to guess what the text means. |
| **Prompt** | The instructions sent to the model along with the photo. |

## React and Cloudflare terms (Part D)

| Term | What it means |
|---|---|
| **React** | A JavaScript library for building pages out of components that update themselves when data changes. |
| **TypeScript** | JavaScript with types: you say what shape data has, and mistakes show up before the code runs (`tsc`). |
| **Component** | A reusable piece of a React page, written as a function that returns what to show (like `ListingCard`). |
| **Hook** | A React function like `useState` or `useEffect` that gives a component memory or side effects. |
| **Vite** | The tool that runs the React site while you develop and bundles it into small files for production. |
| **Single-page app (SPA)** | A site where the browser loads one HTML page and React switches pages without reloading. |
| **React Router** | The library that maps addresses like `/listing/abc` to React pages. |
| **Cloudflare** | A company whose network sits in front of websites. Its free plan hosts static sites and small programs. |
| **Cloudflare Worker** | A small program that runs on Cloudflare's network for each request. Ours forwards API calls and adds share previews. |
| **Static assets** | Files that never change per visitor (HTML, JS, CSS). Cloudflare serves them free and without limit. |
| **wrangler** | Cloudflare's command-line tool for running and deploying Workers (`wrangler dev`, `wrangler deploy`). |
| **workers.dev** | The free address Cloudflare gives each Worker, like `plant-seed-swap.you.workers.dev`. |
| **HTMLRewriter** | A Worker feature that edits HTML as it streams by; we use it to add `og:` tags. |
| **API origin** | The base address of the API (your Cloud Run URL) that the Worker forwards to. |
| **CORS** | Browser rules for calling a different site's API. Not needed here because the Worker makes everything one site. |
| **JSON API** | URLs that return data (JSON) instead of pages, so any client (web or mobile) can use them. |
| **React Native / Expo** | Ways to build phone apps with React and TypeScript; a likely next step that reuses `types.ts` and `api.ts`. |

## Future milestone terms

From the planned "chat with your documents" milestone.

| Term | What it means |
|---|---|
| **Vertex AI** | Google Cloud's AI platform, for using and building machine learning models. No always-free tier, and trial credit can't pay for Gemini on it (trials from 2026-11-16 on). |
| **Gemini** | Google's family of AI language models. |
| **Embedding** | A list of numbers that represents the meaning of a piece of text, so similar texts have similar numbers. |
| **Vector search** | Finding the stored embeddings closest to a question's embedding, which finds the most relevant text. Firestore supports it. |
| **Chunking** | Splitting a long document into smaller pieces before making embeddings. |
| **RAG (retrieval-augmented generation)** | Finding relevant text first, then giving it to an AI model so it answers from your documents. |
| **Document AI** | Google's service for pulling text and structure out of PDFs and scans. |
