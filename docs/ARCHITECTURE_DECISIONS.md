# Architectural decisions: plant swap board

Why the app is built the way it is, and what we looked at instead. The step-by-step guide is in [README.md](README.md).

Each decision lists the choice, the reasons, and the alternatives we didn't pick. Dates are when we decided.

---

## 1. Database: Firestore (2026-12-19)

**Choice:** Firestore, Standard edition, Native mode, one `(default)` database in `us-central1`.

**A common mix-up:** Firebase is only used for **sign-in**. The database is **Firestore**, a Google Cloud database. It also appears in the Firebase console because Firebase and GCP share the same project, but it's one and the same database.

**Why Firestore**
- **Always free at our size:** 1 GiB stored, 50,000 reads and 20,000 writes a day, with no end date.
- **No server to run.** Nothing to size, start or patch, and it costs nothing while idle, like Cloud Run.
- **The data fits it.** Listings and offers are small separate records with simple queries ("open listings, newest first"), which is what a document database is built for.

**Alternatives we didn't pick**

| Database | What it's like | Good for | Why not here |
|---|---|---|---|
| **Cloud SQL** (PostgreSQL, MySQL, SQL Server) | Classic relational database: tables, SQL, joins | Most normal business apps | **No always-free tier.** It's a server that runs 24/7, so even the smallest one bills every hour. The pick if cost weren't a concern. |
| **AlloyDB** | Google's high-performance PostgreSQL | Large, demanding PostgreSQL workloads | Built for big workloads; only a short free trial. |
| **Spanner** | SQL that scales globally across regions | Banks, global apps with huge traffic | Far more than we need; only a 90-day free trial instance. |
| **Bigtable** | Huge, fast key-value store | Billions of rows: sensor data, ad tech | No free tier, and the wrong shape for small records. |
| **BigQuery** | Data warehouse for analysis | Charts and reports over lots of data | Free at small size, but built for analysis, not a website's quick reads and writes. (Fits the harvest tracker idea.) |
| **Memorystore** (Redis, Valkey) | In-memory cache | Speeding up a busy app | A cache, not a main database; runs 24/7 with no free tier. |
| **Firebase Realtime Database** | One big JSON tree that syncs live | Chat, live presence | The older Firebase database; Firestore replaced it for most uses. |
| **Firestore in Datastore mode** | Firestore with an older API | Apps from the old App Engine days | Same engine, older interface. Native mode is current. |

**The tradeoff we accepted:** Firestore has no joins and no real SQL. "My offers with each listing's title" takes two reads instead of one query, and queries are planned up front (that's why setup step A4 creates indexes). For a small app, that's a fair trade for $0.

**Later:** Cloud SQL would be a good next thing to learn. It would spend a little trial credit (not real money), so we'd confirm before using it.

---

## 2. Sign-in: Firebase Authentication on Identity Platform (2026-12-19)

**Choice:** Google sign-in only, through Firebase Authentication, set up in the Firebase console.

**Why**
- Free up to 50,000 monthly active users.
- No passwords stored or handled by our code. Neighbors use the Google account they already have.
- The Firebase console turns on Google sign-in in one click, including the OAuth client and consent screen.

**How the pieces relate**
- **Identity Platform** (API: `identitytoolkit.googleapis.com`) is the sign-in engine. It runs every time someone signs in.
- **Firebase Management API** (`firebase.googleapis.com`) links Firebase to the project and registers the web app. It's only used during setup.
- "Firebase Authentication" and "Identity Platform" are two names for the same product.

**Alternatives**
- **Identity Platform from the GCP console:** same engine, but more manual setup for the web app.
- **Everything from Cloud Shell:** the Firebase CLI can add Firebase, register the app and publish rules, but turning on Google sign-in by hand needs several extra steps. Kept as an option.
- **Phone (SMS) or email-link sign-in:** SMS is billed, so it's off.

---

## 3. Data access: only the server touches the database (2026-12-19)

**Choice:** the browser never talks to Firestore. Flask verifies each request's ID token, then reads or writes using the `plant-swap-web` service account. Firestore security rules deny all browser access.

**Why:** every check (who owns a listing, daily limits, input validation) lives in one place, in Python, where it's easy to read and test. It also keeps the IAM lesson clean: the app's power comes from its service account's role.

**Alternative:** browsers write to Firestore directly, protected by security rules. That's common with Firebase, but it puts the logic in a separate rules language and makes the daily caps harder.

---

## 4. Hosting: Cloud Run, public, max 2 instances (2026-12-19)

**Choice:** one Flask service on Cloud Run, `--min-instances 0`, `--max-instances 2`, opened to the internet with an `allUsers` Cloud Run Invoker grant.

**Why:** it scales to zero (idle costs nothing), has a free monthly allowance, and is what the photo tagger uses. The instance cap limits how fast any usage could grow if a bot hammered the site.

**Alternatives:** App Engine (older, less flexible), Firebase Hosting plus Cloud Functions (more moving parts), a Compute Engine VM (runs 24/7 and needs patching).

---

## 5. Language: Python and Flask (2026-12-19)

**Choice:** Python 3.13 and Flask.

**Why:** it matches the photo tagger, so the layout and patterns carry over and the attention goes to GCP (IAM, sign-in, Firestore) instead of a new language.

**Alternative considered:** Node.js with TypeScript. One language for browser and server, and types catch mistakes early, but more setup and nothing to reuse. A good choice for a later project.

---

## 6. A separate GCP project: `plant-and-seed-swap` (2026-12-19, ID chosen 2026-12-20)

**Why:** Firestore gives free quota to only one database per project, and the photo tagger already uses its project's. Sign-in's free allowance is also per project. A separate project also makes cleanup one command (`gcloud projects delete`).

**Shared with the photo tagger anyway:** Cloud Run, Cloud Build, Artifact Registry and Cloud Storage allowances count per billing account.

---

## 7. Region: `us-central1` (2026-12-19)

**Why:** one of only three regions where Cloud Storage is free (with `us-east1` and `us-west1`), in Cloud Run's cheapest price tier, and the region the photo tagger uses. `us-east1` would be slightly closer to New York but isn't worth splitting the two projects.

---

## 8. IAM: separate service accounts, deploy by impersonation (2026-12-19)

**Choice:** three service accounts (`plant-swap-web` runs the app, `plant-swap-build` builds containers, `plant-swap-deployer` deploys). People impersonate the deployer instead of deploying as Owner. No service account keys. Each person uses their own Google account; nobody shares a login.

**Why:** least privilege, and it's the hands-on IAM practice the project is for. Details and exercises are in README Part A (A6, A7) and Part C.

---

## 9. Tools: Cloud Shell for every command (2026-12-19)

**Why:** free, in the browser, with `gcloud` already installed. It works the same on Windows as anywhere else, so nothing needs installing on a PC.

---

## 10. Offers as a top-level collection, writes through JSON APIs (2026-12-24)

**Choice:** offers live in `offers/{listingId}__{fromUid}` instead of under each listing. The board and listing pages are rendered by Flask; posting, offers and My swaps go through small JSON endpoints (`/api/...`) that the page calls with the signed-in user's ID token.

**Why**
- "Offers I received" and "offers I made" are each one query on one field, so no extra indexes and few reads.
- The document ID makes "one offer per person per listing" automatic.
- Sending the ID token in a header on each API call avoids cookies and sessions, and every write is checked on the server.

**Alternatives:** offers as a subcollection of each listing (needs collection-group indexes for "offers I made"); Firebase session cookies so plain HTML forms work (more setup, more to get wrong).

---

## 11. Plant family trees as the signature feature (2026-12-24)

**Choice:** each listing belongs to a plant family (`plants/{plantId}`). Passing on a plant you received creates a child listing (`parentListingId`, `generation + 1`). The family page draws the tree from one query (`listings where plantId == X`).

**Why:** it's the one thing a Facebook group or a generic swap app can't do, and "this plant has grown in 23 homes" is a story people share, which brings new neighbors in. It needed only a few fields and one page, at $0.

**Design notes**
- Only the person whose offer was accepted can continue a family, so the tree reflects real swaps.
- Counts (homes, neighborhoods, generations) are kept on the plant doc and updated inside the same transactions as posting and accepting, so the family page doesn't have to recount.
- The public tree shows first names only.

**Alternatives:** computing counts on every page view (more reads), or storing the tree as one big document (hits Firestore's 1 MiB document limit and makes concurrent swaps conflict).

## 12. AI helper: Gemini API free tier, not Vertex AI (2026-12-25)

**Choice:** "What plant is this?" on the post form calls the Gemini API (Google AI Studio) with the free-tier model `gemini-3.5-flash-lite`. The API key is created in a separate AI Studio project with **no billing account**, stored in Secret Manager, and read only by `plant-swap-web` (Secret Accessor on that one secret). The server shrinks the photo, strips metadata, and asks for a fixed JSON shape (structured output).

**Why:** the zero-cost rule. Gemini on Vertex AI has no free allowance, and Google's Free Trial page says the trial credit can't pay for Gemini on Vertex AI (trials from 2026-11-16 on) or for the Gemini API. The Gemini API's free tier is the only way to use Gemini at $0, and a project without billing can't be moved to a paid tier by accident.

| Option | Cost | Why not chosen |
|---|---|---|
| **Gemini API free tier (chosen)** | $0, with daily limits | Free-tier content may be used to improve Google's products, so the button is optional and the form says so. |
| Vertex AI Gemini | Paid; trial credit can't cover it | Breaks the $0 rule. Worth it later for privacy terms, IAM-based access with no API key, and higher limits. |
| Cloud Vision API labels | 1,000 units a month free | Gives generic labels ("houseplant", "leaf"), not a name, title or care tip. |

**Design notes**
- Calls go through our server, never from the browser, so the key stays secret and daily caps (20 per person, 200 for the app) apply.
- If Gemini fails or hits its limit, the form still works by hand.
- The model name is a setting (`GEMINI_MODEL`), so it can change without code edits when Google retires a model.

## 13. React + TypeScript front end on Cloudflare, Flask API stays on Cloud Run (2027-01-01)

**Choice:** the site people see is a React + TypeScript app (Vite), served by a Cloudflare Worker with static assets. The Worker forwards `/api/*` and `/photo/*` to the Flask app on Cloud Run, and fills in share-preview tags on `/plant/*` pages. Flask gained read APIs (`/api/config`, `/api/listings`, `/api/listings/{id}`, `/api/plants/{id}`), documented in [API.md](API.md). The old server-rendered pages still work on the Cloud Run URL.

**Why:** the person wants to learn React with TypeScript and later build a mobile app. One JSON API for every client makes the mobile app mostly a new UI. Cloudflare serves the React files free and without limit, and the back end built and secured on GCP (IAM, Firestore, Secret Manager) doesn't change.

**Why a Worker in front, not the browser calling Cloud Run directly:**
- One address for everything, so no CORS setup and sign-in tokens never cross sites.
- Photos are cached at Cloudflare, which saves Cloud Run's free 1 GiB of outbound data.
- Chat apps don't run JavaScript, so a plain React page can't give a family link a rich preview. The Worker adds the tags.

**Cost guard:** only `/api/*`, `/photo/*` and `/plant/*` run Worker code (the free plan allows 100,000 a day; past that Cloudflare answers with an error, it doesn't bill). Static files don't count.

| Option | Why not chosen |
|---|---|
| Keep Flask templates | Works, but doesn't teach React or give a mobile-ready API. |
| React on Firebase Hosting | Also free, but the person chose Cloudflare. |
| Move the back end to Cloudflare too (Workers + D1) | Drops the GCP learning goal and everything already built there. |

