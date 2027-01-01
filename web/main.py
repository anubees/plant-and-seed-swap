"""Plant swap board: steps B1 to B7.

B1  board of open listings          GET  /
B2  Google sign-in                   POST /api/me
B3  post a listing                   POST /api/listings
B4  offers: make, accept, decline    POST /api/listings/<id>/offers
                                     POST /api/offers/<id>/accept | /decline
    my swaps page + its data         GET  /mine, GET /api/mine
    withdraw my listing              POST /api/listings/<id>/withdraw
B5  one photo per listing           POST /api/listings/<id>/photo, GET /photo/<id>/<size>.jpg
B6  plant family trees               GET  /plant/<plantId>
B7  "What plant is this?" (Gemini)   POST /api/identify
B8  read APIs for the React site and a future mobile app (docs/API.md)
                                     GET /api/config, /api/listings, /api/listings/<id>, /api/plants/<id>
    "pass it on": post a cutting from a plant you received (parentListingId)

Concepts:
- Cloud Run runs this Flask app as the service account plant-swap-web. Firestore
  security rules don't apply to it; IAM does. Browsers can't reach Firestore at all.
- Every write needs a signed-in user: the browser sends a Firebase ID token in the
  Authorization header, and current_user() verifies it. Neighbors are app users,
  not IAM principals, so the checks below ("only the owner can accept") are ours.
- Free-tier guards: per-person daily limits and an app-wide daily write budget,
  counted in usage/{YYYY-MM-DD}. Nothing is ever deleted, so the web app's IAM role
  never needs delete permission.
- Accepting an offer is a Firestore transaction: the offer, the listing and the
  other offers all change together, or none of them do.
- Photos (B5): stored in a private Cloud Storage bucket. The app shrinks each upload
  to two JPEGs (a ~1200 px "full" and a ~360 px "thumb"), so storage and data sent
  stay tiny. The app serves them itself (/photo/...), keeps recent thumbnails in
  memory, and tells browsers to cache them, which saves Storage reads and
  outbound data. The web app's IAM roles on the bucket are create + read, no delete.
- AI helper (B7): the post form can send its photo to Gemini through the Gemini API
  (Google AI Studio, free tier) and fill in the plant's name, kind and a care tip.
  The API key lives in Secret Manager; Cloud Run hands it to the app as the
  GEMINI_API_KEY environment variable (--set-secrets). Daily caps keep it free.
- Family trees: every listing belongs to a plant family (plants/{plantId}). A listing
  posted with parentListingId continues the family of a plant you received in a swap,
  one generation further down. The plant doc counts the homes and neighborhoods it
  has reached.
"""

import io
import logging
import os
from collections import OrderedDict
from datetime import datetime, timezone

import firebase_admin
from firebase_admin import auth
from flask import Flask, Response, abort, jsonify, render_template, request, url_for
from google.cloud import firestore, storage
from google.cloud.firestore import FieldFilter
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel
from werkzeug.middleware.proxy_fix import ProxyFix

PAGE_SIZE = 20  # keeps reads per page low: 50,000 free reads a day ~ 2,500 pages
KINDS = ("seed", "cutting", "plant")

# Free-tier guards (see README "Why this costs $0"). Firestore gives 20,000 free writes a day.
MAX_LISTINGS_PER_PERSON_PER_DAY = int(os.environ.get("MAX_LISTINGS_PER_DAY", 10))
MAX_OFFERS_PER_PERSON_PER_DAY = int(os.environ.get("MAX_OFFERS_PER_DAY", 30))
MAX_WRITES_PER_DAY = int(os.environ.get("MAX_WRITES_PER_DAY", 5000))

LIMITS = {"plantName": 60, "title": 80, "description": 500, "wants": 200, "neighborhood": 60, "message": 300}

PROJECT_ID = os.environ.get("FIREBASE_PROJECT_ID") or os.environ.get("GOOGLE_CLOUD_PROJECT", "")
# The web config from Firebase (setup step A5). Not secret: it only names the project.
FIREBASE_CONFIG = {
    "apiKey": os.environ.get("FIREBASE_API_KEY", ""),
    "authDomain": f"{PROJECT_ID}.firebaseapp.com",
    "projectId": PROJECT_ID,
}

# Photos (B5). Leave PHOTO_BUCKET empty to run without photos.
PHOTO_BUCKET = os.environ.get("PHOTO_BUCKET", "")
MAX_UPLOAD_BYTES = 10 * 1024 * 1024          # what a phone photo can be before we shrink it
PHOTO_SIZES = {"full": 1200, "thumb": 360}  # longest side in pixels
THUMB_CACHE_ITEMS = 300                      # ~20 KB each, so a few MB of memory

# AI helper (B7). Leave GEMINI_API_KEY empty to run without it.
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")  # a free-tier model that reads images
MAX_AI_PER_PERSON_PER_DAY = int(os.environ.get("MAX_AI_PER_DAY", 20))
MAX_AI_PER_DAY = int(os.environ.get("MAX_AI_TOTAL_PER_DAY", 200))  # well under the free tier's daily limits

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)  # Cloud Run is HTTPS in front of us
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES + 64 * 1024
_db = firestore.Client(project=PROJECT_ID or None)
_bucket = storage.Client(project=PROJECT_ID or None).bucket(PHOTO_BUCKET) if PHOTO_BUCKET else None
_gemini = None
if GEMINI_API_KEY:
    from google import genai
    from google.genai import types as genai_types
    _gemini = genai.Client(api_key=GEMINI_API_KEY)
_thumbs = OrderedDict()  # small in-memory cache: listing id -> thumbnail bytes
firebase_admin.initialize_app(options={"projectId": PROJECT_ID} if PROJECT_ID else None)


class ApiError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


@app.context_processor
def _template_globals():
    return {"photos_enabled": bool(_bucket), "ai_enabled": bool(_gemini)}


@app.errorhandler(ApiError)
def _api_error(e):
    return jsonify(error=str(e)), e.status


# ---------- helpers ----------

def now():
    return datetime.now(timezone.utc)


def current_user():
    """Return the verified token claims for this request, or None if not signed in."""
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    try:
        return auth.verify_id_token(header.removeprefix("Bearer "))
    except Exception as e:  # bad, expired or forged token, or a key-fetch problem
        logging.warning("ID token rejected: %s", e)
        return None


def require_user():
    user = current_user()
    if user is None:
        raise ApiError("Please sign in first.", 401)
    return user


def clean(data, field, required=True):
    value = str(data.get(field, "") or "").strip()
    if required and not value:
        raise ApiError(f"Please fill in {field}.")
    if len(value) > LIMITS[field]:
        raise ApiError(f"{field} is too long (max {LIMITS[field]} characters).")
    return value


def usage_ref():
    return _db.collection("usage").document(now().strftime("%Y-%m-%d"))


def check_budget(usage_snap, uid, counter, per_person_max, writes):
    """Raise if this action would pass a daily limit. Returns the usage update to write."""
    usage = usage_snap.to_dict() if usage_snap.exists else {}
    if usage.get("writes", 0) + writes > MAX_WRITES_PER_DAY:
        raise ApiError("The board is busy today. Please try again tomorrow.", 429)
    key = f"{counter}_{uid}"
    if counter and usage.get(key, 0) >= per_person_max:
        raise ApiError(f"You've reached today's limit of {per_person_max}. Try again tomorrow.", 429)
    update = {"writes": firestore.Increment(writes)}
    if counter:
        update[key] = firestore.Increment(1)
    return update


# ---------- pages ----------

@app.get("/")
def index():
    kind = request.args.get("kind", "")
    if kind and kind not in KINDS:
        abort(400, "Unknown kind.")
    before = request.args.get("before", "")

    query = _db.collection("listings").where(filter=FieldFilter("status", "==", "open"))
    if kind:
        query = query.where(filter=FieldFilter("kind", "==", kind))
    query = query.order_by("createdAt", direction=firestore.Query.DESCENDING)
    if before:
        try:
            query = query.start_after({"createdAt": datetime.fromisoformat(before)})
        except ValueError:
            abort(400, "Bad page marker.")

    listings = [d.to_dict() | {"id": d.id} for d in query.limit(PAGE_SIZE).stream()]
    next_before = listings[-1]["createdAt"].isoformat() if len(listings) == PAGE_SIZE else ""

    # "Pass it on" links from My swaps open the form with ?from=<listing you received>.
    parent = None
    from_id = request.args.get("from", "")
    if from_id:
        snap = _db.collection("listings").document(from_id).get()
        if snap.exists:
            parent = snap.to_dict() | {"id": snap.id}
    return render_template("index.html", listings=listings, kind=kind, kinds=KINDS,
                           next_before=next_before, parent=parent, firebase_config=FIREBASE_CONFIG)


@app.get("/listing/<listing_id>")
def listing_page(listing_id):
    snap = _db.collection("listings").document(listing_id).get()
    if not snap.exists:
        abort(404)
    listing = snap.to_dict() | {"id": snap.id}
    plant = None
    if listing.get("plantId"):
        p = _db.collection("plants").document(listing["plantId"]).get()
        plant = p.to_dict() | {"id": p.id} if p.exists else None
    return render_template("listing.html", l=listing, plant=plant, firebase_config=FIREBASE_CONFIG)


def first_name(name):
    return (name or "A neighbor").split()[0]


@app.get("/plant/<plant_id>")
def plant_page(plant_id):
    """A plant family's page: how far it has spread, and its tree of swaps."""
    p = _db.collection("plants").document(plant_id).get()
    if not p.exists:
        abort(404)
    plant = p.to_dict() | {"id": p.id}
    members = [d.to_dict() | {"id": d.id} for d in
               _db.collection("listings").where(filter=FieldFilter("plantId", "==", plant_id)).limit(200).stream()]
    for m in members:
        m["ownerFirst"] = first_name(m.get("ownerName"))
        m["children"] = []
    by_id = {m["id"]: m for m in members}
    roots = []
    for m in sorted(members, key=lambda m: m["createdAt"]):
        parent = by_id.get(m.get("parentListingId"))
        (parent["children"] if parent else roots).append(m)
    with_photo = [m for m in sorted(members, key=lambda m: m["createdAt"]) if m.get("photo")]
    og_image = url_for("photo", listing_id=with_photo[0]["id"], size="full", _external=True) if with_photo else ""
    return render_template("plant.html", plant=plant, roots=roots, og_image=og_image,
                           homes=len(plant.get("homeUids", [])),
                           neighborhoods=len([n for n in plant.get("neighborhoods", []) if n]),
                           firebase_config=FIREBASE_CONFIG)


@app.get("/mine")
def mine_page():
    return render_template("mine.html", firebase_config=FIREBASE_CONFIG)


@app.get("/healthz")
def healthz():
    return "ok"


# ---------- B8 read APIs (React site on Cloudflare, future mobile app) ----------
# Same data as the pages above, as JSON. Public: no sign-in needed to browse.
# Only what a visitor may see is returned: first names, counts instead of user ids.

def public_listing(d):
    keep = ("title", "kind", "description", "wants", "neighborhood", "status", "photo", "ownerUid",
            "plantId", "plantName", "parentListingId", "generation", "createdAt")
    out = {k: d.get(k) for k in keep if d.get(k) is not None}
    out["id"] = d["id"]
    out["ownerFirst"] = first_name(d.get("ownerName"))
    out.setdefault("generation", 1)
    return _iso(out)


def public_plant(p):
    return _iso({
        "id": p["id"], "name": p.get("name", ""), "kind": p.get("kind", ""),
        "rootListingId": p.get("rootListingId", ""), "startedBy": p.get("startedBy", ""),
        "homes": len(p.get("homeUids", [])),
        "neighborhoods": len([n for n in p.get("neighborhoods", []) if n]),
        "maxGeneration": p.get("maxGeneration", 1), "createdAt": p.get("createdAt"),
    })


@app.get("/api/config")
def api_config():
    """Everything a client needs to start: Firebase sign-in settings and which features are on."""
    return jsonify(firebase=FIREBASE_CONFIG, photos=bool(_bucket), ai=bool(_gemini),
                   kinds=list(KINDS), limits=LIMITS, pageSize=PAGE_SIZE)


@app.get("/api/listings")
def api_listings():
    kind = request.args.get("kind", "")
    if kind and kind not in KINDS:
        raise ApiError("Unknown kind.")
    query = _db.collection("listings").where(filter=FieldFilter("status", "==", "open"))
    if kind:
        query = query.where(filter=FieldFilter("kind", "==", kind))
    query = query.order_by("createdAt", direction=firestore.Query.DESCENDING)
    before = request.args.get("before", "")
    if before:
        try:
            query = query.start_after({"createdAt": datetime.fromisoformat(before)})
        except ValueError:
            raise ApiError("Bad page marker.")
    docs = [d.to_dict() | {"id": d.id} for d in query.limit(PAGE_SIZE).stream()]
    next_before = docs[-1]["createdAt"].isoformat() if len(docs) == PAGE_SIZE else ""
    return jsonify(listings=[public_listing(d) for d in docs], nextBefore=next_before)


@app.get("/api/listings/<listing_id>")
def api_listing(listing_id):
    snap = _db.collection("listings").document(listing_id).get()
    if not snap.exists:
        raise ApiError("That listing doesn't exist.", 404)
    listing = snap.to_dict() | {"id": snap.id}
    plant = None
    if listing.get("plantId"):
        p = _db.collection("plants").document(listing["plantId"]).get()
        plant = public_plant(p.to_dict() | {"id": p.id}) if p.exists else None
    return jsonify(listing=public_listing(listing), plant=plant)


@app.get("/api/plants/<plant_id>")
def api_plant(plant_id):
    """A plant family and its tree. Each node is a listing with a 'children' list."""
    p = _db.collection("plants").document(plant_id).get()
    if not p.exists:
        raise ApiError("That plant family doesn't exist.", 404)
    members = sorted((d.to_dict() | {"id": d.id} for d in
                      _db.collection("listings").where(filter=FieldFilter("plantId", "==", plant_id)).limit(200).stream()),
                     key=lambda m: m["createdAt"])
    nodes = {m["id"]: public_listing(m) | {"children": []} for m in members}
    roots = []
    for m in members:
        parent = nodes.get(m.get("parentListingId"))
        (parent["children"] if parent else roots).append(nodes[m["id"]])
    cover = next((m["id"] for m in members if m.get("photo")), "")
    return jsonify(plant=public_plant(p.to_dict() | {"id": p.id}), tree=roots,
                   coverPhoto=f"/photo/{cover}/full.jpg" if cover else "")


# ---------- API: sign-in ----------

@app.post("/api/me")
def me():
    """Called by every page right after sign-in. Creates users/{uid} the first time."""
    user = require_user()
    ref = _db.collection("users").document(user["uid"])
    snap = ref.get()
    if not snap.exists:
        profile = {"displayName": user.get("name", ""), "email": user.get("email", ""),
                   "neighborhood": "", "createdAt": now()}
        ref.set(profile)
    else:
        profile = snap.to_dict()
    return jsonify(uid=user["uid"], name=profile.get("displayName", ""),
                   email=profile.get("email", ""), neighborhood=profile.get("neighborhood", ""),
                   new=not snap.exists)


# ---------- API: B3 post a listing ----------

@app.post("/api/listings")
def create_listing():
    user = require_user()
    data = request.get_json(silent=True) or {}
    kind = data.get("kind", "")
    if kind not in KINDS:
        raise ApiError("Pick seed, cutting or plant.")
    listing = {
        "ownerUid": user["uid"],
        "ownerName": user.get("name", ""),
        "kind": kind,
        "title": clean(data, "title"),
        "description": clean(data, "description", required=False),
        "wants": clean(data, "wants", required=False),
        "neighborhood": clean(data, "neighborhood", required=False),
        "status": "open",
        "createdAt": now(),
    }
    listing_ref = _db.collection("listings").document()
    parent_id = str(data.get("parentListingId", "") or "").strip()
    plant_name = clean(data, "plantName", required=False)

    @firestore.transactional
    def run(tx):
        # Reads first: usage, and for "pass it on" the parent listing, its accepted offer and its plant.
        usage = usage_ref().get(transaction=tx)
        if parent_id:
            parent = _db.collection("listings").document(parent_id).get(transaction=tx)
            if not parent.exists or not parent.to_dict().get("plantId"):
                raise ApiError("That plant can't be passed on.")
            p = parent.to_dict()
            accepted = None
            if p.get("status") == "traded" and p.get("acceptedOfferId"):
                accepted = _db.collection("offers").document(p["acceptedOfferId"]).get(transaction=tx)
            if not accepted or not accepted.exists or accepted.get("fromUid") != user["uid"]:
                raise ApiError("You can only pass on a plant you received in a swap.", 403)
            plant_ref = _db.collection("plants").document(p["plantId"])
            plant = plant_ref.get(transaction=tx)
            generation = int(p.get("generation", 1)) + 1
            family = {"plantId": p["plantId"], "parentListingId": parent_id, "generation": generation,
                      "plantName": p.get("plantName", "")}
            plant_update = {"neighborhoods": firestore.ArrayUnion([listing["neighborhood"]]),
                            "homeUids": firestore.ArrayUnion([user["uid"]]),
                            "maxGeneration": max(generation, (plant.to_dict() or {}).get("maxGeneration", 1))}
        else:
            # A brand-new family: this listing is its first generation.
            plant_ref = _db.collection("plants").document(listing_ref.id)
            family = {"plantId": plant_ref.id, "parentListingId": "", "generation": 1,
                      "plantName": plant_name or listing["title"]}
            plant_update = {"name": family["plantName"], "kind": listing["kind"], "rootListingId": listing_ref.id,
                            "startedBy": first_name(listing["ownerName"]), "createdAt": listing["createdAt"],
                            "neighborhoods": [listing["neighborhood"]], "homeUids": [user["uid"]],
                            "maxGeneration": 1}

        update = check_budget(usage, user["uid"], "listings", MAX_LISTINGS_PER_PERSON_PER_DAY, writes=3)
        tx.set(listing_ref, listing | family)
        tx.set(plant_ref, plant_update, merge=True)
        tx.set(usage_ref(), update, merge=True)

    run(_db.transaction())
    return jsonify(id=listing_ref.id), 201


@app.post("/api/listings/<listing_id>/withdraw")
def withdraw_listing(listing_id):
    user = require_user()
    ref = _db.collection("listings").document(listing_id)

    @firestore.transactional
    def run(tx):
        snap = ref.get(transaction=tx)
        usage = usage_ref().get(transaction=tx)
        if not snap.exists or snap.get("ownerUid") != user["uid"]:
            raise ApiError("Only the person who posted it can withdraw it.", 403)
        if snap.get("status") != "open":
            raise ApiError("This listing is already closed.")
        update = check_budget(usage, user["uid"], None, 0, writes=2)
        tx.update(ref, {"status": "withdrawn"})
        tx.set(usage_ref(), update, merge=True)

    run(_db.transaction())
    return jsonify(ok=True)


# ---------- API: B4 offers ----------
# Offers live in a top-level "offers" collection with listingId, ownerUid and fromUid,
# so "offers I received" and "offers I made" are simple one-field queries (no extra
# indexes). The document ID is "<listingId>__<fromUid>", so one person can make at
# most one offer per listing.

@app.post("/api/listings/<listing_id>/offers")
def make_offer(listing_id):
    user = require_user()
    data = request.get_json(silent=True) or {}
    message = clean(data, "message")
    listing_ref = _db.collection("listings").document(listing_id)
    offer_ref = _db.collection("offers").document(f"{listing_id}__{user['uid']}")

    @firestore.transactional
    def run(tx):
        listing = listing_ref.get(transaction=tx)
        existing = offer_ref.get(transaction=tx)
        usage = usage_ref().get(transaction=tx)
        if not listing.exists or listing.get("status") != "open":
            raise ApiError("This listing isn't open for offers.")
        if listing.get("ownerUid") == user["uid"]:
            raise ApiError("You can't make an offer on your own listing.")
        if existing.exists:
            raise ApiError("You've already made an offer on this listing.")
        update = check_budget(usage, user["uid"], "offers", MAX_OFFERS_PER_PERSON_PER_DAY, writes=2)
        tx.set(offer_ref, {
            "listingId": listing_id,
            "listingTitle": listing.get("title"),
            "ownerUid": listing.get("ownerUid"),
            "fromUid": user["uid"],
            "fromName": user.get("name", ""),
            "message": message,
            "status": "pending",
            "createdAt": now(),
        })
        tx.set(usage_ref(), update, merge=True)

    run(_db.transaction())
    return jsonify(id=offer_ref.id), 201


@app.post("/api/offers/<offer_id>/accept")
def accept_offer(offer_id):
    user = require_user()
    offer_ref = _db.collection("offers").document(offer_id)

    @firestore.transactional
    def run(tx):
        # A transaction does all its reads first, then all its writes.
        offer = offer_ref.get(transaction=tx)
        if not offer.exists:
            raise ApiError("Offer not found.", 404)
        if offer.get("ownerUid") != user["uid"]:
            raise ApiError("Only the listing's owner can accept offers.", 403)
        if offer.get("status") != "pending":
            raise ApiError("This offer isn't pending any more.")
        listing_ref = _db.collection("listings").document(offer.get("listingId"))
        listing = listing_ref.get(transaction=tx)
        if listing.get("status") != "open":
            raise ApiError("This listing is already closed.")
        others = [o for o in tx.get(_db.collection("offers").where(
                      filter=FieldFilter("listingId", "==", offer.get("listingId"))))
                  if o.id != offer_id and o.get("status") == "pending"]
        usage = usage_ref().get(transaction=tx)
        plant_id = listing.to_dict().get("plantId")
        update = check_budget(usage, user["uid"], None, 0, writes=4 + len(others))

        tx.update(offer_ref, {"status": "accepted", "decidedAt": now()})
        tx.update(listing_ref, {"status": "traded", "acceptedOfferId": offer_id})
        for o in others:
            tx.update(o.reference, {"status": "declined", "decidedAt": now()})
        if plant_id:  # the plant family has reached one more home
            tx.set(_db.collection("plants").document(plant_id),
                   {"homeUids": firestore.ArrayUnion([offer.get("fromUid")])}, merge=True)
        tx.set(usage_ref(), update, merge=True)

    run(_db.transaction())
    return jsonify(ok=True)


@app.post("/api/offers/<offer_id>/decline")
def decline_offer(offer_id):
    user = require_user()
    offer_ref = _db.collection("offers").document(offer_id)

    @firestore.transactional
    def run(tx):
        offer = offer_ref.get(transaction=tx)
        usage = usage_ref().get(transaction=tx)
        if not offer.exists:
            raise ApiError("Offer not found.", 404)
        if offer.get("ownerUid") != user["uid"]:
            raise ApiError("Only the listing's owner can decline offers.", 403)
        if offer.get("status") != "pending":
            raise ApiError("This offer isn't pending any more.")
        update = check_budget(usage, user["uid"], None, 0, writes=2)
        tx.update(offer_ref, {"status": "declined", "decidedAt": now()})
        tx.set(usage_ref(), update, merge=True)

    run(_db.transaction())
    return jsonify(ok=True)


# ---------- B5 photos ----------

def shrink(raw, longest_side, quality):
    """Return JPEG bytes no bigger than longest_side, upright, without camera metadata."""
    img = Image.open(io.BytesIO(raw))
    img = ImageOps.exif_transpose(img).convert("RGB")  # applies phone rotation, drops EXIF (and GPS)
    img.thumbnail((longest_side, longest_side))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=quality, optimize=True, progressive=True)
    return out.getvalue()


@app.post("/api/listings/<listing_id>/photo")
def upload_photo(listing_id):
    user = require_user()
    if not _bucket:
        raise ApiError("Photos aren't switched on for this site.", 503)
    file = request.files.get("photo")
    if not file:
        raise ApiError("Please choose a photo.")
    raw = file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise ApiError("That photo is too big (max 10 MB).")
    try:
        Image.open(io.BytesIO(raw)).verify()  # is it really an image?
        full = shrink(raw, PHOTO_SIZES["full"], 82)
        thumb = shrink(raw, PHOTO_SIZES["thumb"], 72)
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise ApiError("That file isn't a photo we can read. Try a JPEG or PNG.")

    ref = _db.collection("listings").document(listing_id)

    @firestore.transactional
    def claim(tx):
        snap = ref.get(transaction=tx)
        usage = usage_ref().get(transaction=tx)
        if not snap.exists or snap.get("ownerUid") != user["uid"]:
            raise ApiError("Only the person who posted it can add a photo.", 403)
        if snap.to_dict().get("photo"):
            raise ApiError("This listing already has a photo.")
        update = check_budget(usage, user["uid"], None, 0, writes=2)
        tx.update(ref, {"photo": f"listings/{listing_id}"})
        tx.set(usage_ref(), update, merge=True)

    claim(_db.transaction())
    for size, data in (("full", full), ("thumb", thumb)):
        blob = _bucket.blob(f"listings/{listing_id}/{size}.jpg")
        blob.cache_control = "public, max-age=31536000"
        blob.upload_from_string(data, content_type="image/jpeg")
    return jsonify(ok=True, url=url_for("photo", listing_id=listing_id, size="full")), 201


@app.get("/photo/<listing_id>/<size>.jpg")
def photo(listing_id, size):
    if size not in PHOTO_SIZES or not _bucket:
        abort(404)
    data = _thumbs.get(listing_id) if size == "thumb" else None
    if data is None:
        blob = _bucket.blob(f"listings/{listing_id}/{size}.jpg")
        try:
            data = blob.download_as_bytes()
        except Exception:
            abort(404)
        if size == "thumb":
            _thumbs[listing_id] = data
            if len(_thumbs) > THUMB_CACHE_ITEMS:
                _thumbs.popitem(last=False)
    else:
        _thumbs.move_to_end(listing_id)
    # Photos never change once uploaded, so browsers may keep them for a year.
    return Response(data, mimetype="image/jpeg", headers={"Cache-Control": "public, max-age=31536000, immutable"})


# ---------- B7 "What plant is this?" ----------

class PlantGuess(BaseModel):
    """The shape we ask Gemini to answer in (structured output), so we never parse free text."""
    is_plant: bool
    common_name: str
    kind: str            # seed, cutting or plant: what is shown in the photo
    confidence: str      # high, medium or low
    suggested_title: str
    care_tip: str


IDENTIFY_PROMPT = """You help neighbors list plants for a plant and seed swap board.
Look at the photo and answer in JSON:
- is_plant: false if the photo shows no plant, cutting or seeds.
- common_name: the plant's everyday name (for example "Golden pothos"). Empty if unsure.
- kind: "seed" for seeds or seed packets, "cutting" for cuttings or plantlets, otherwise "plant".
- confidence: "high", "medium" or "low".
- suggested_title: a short listing title, at most 60 characters, like "Golden pothos cuttings, rooted".
- care_tip: one friendly sentence of care advice for the new owner, at most 200 characters.
Never include personal information about people or places visible in the photo."""


@app.post("/api/identify")
def identify():
    user = require_user()
    if not _gemini:
        raise ApiError("The AI helper isn't switched on for this site.", 503)
    file = request.files.get("photo")
    if not file:
        raise ApiError("Please choose a photo first.")
    raw = file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise ApiError("That photo is too big (max 10 MB).")
    try:
        small = shrink(raw, 768, 80)  # smaller image = faster, and no camera metadata leaves the app
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise ApiError("That file isn't a photo we can read. Try a JPEG or PNG.")

    # Daily caps: per person, and for the whole app.
    ref = usage_ref()

    @firestore.transactional
    def charge(tx):
        usage = ref.get(transaction=tx)
        if (usage.to_dict() if usage.exists else {}).get("ai_total", 0) >= MAX_AI_PER_DAY:
            raise ApiError("The plant helper has had a busy day. Please try again tomorrow.", 429)
        update = check_budget(usage, user["uid"], "ai", MAX_AI_PER_PERSON_PER_DAY, writes=1)
        update["ai_total"] = firestore.Increment(1)
        tx.set(ref, update, merge=True)

    charge(_db.transaction())

    try:
        response = _gemini.models.generate_content(
            model=GEMINI_MODEL,
            contents=[genai_types.Part.from_bytes(data=small, mime_type="image/jpeg"), IDENTIFY_PROMPT],
            config=genai_types.GenerateContentConfig(
                response_mime_type="application/json", response_schema=PlantGuess, temperature=0.2),
        )
        guess = response.parsed
        if guess is None:
            guess = PlantGuess.model_validate_json(response.text)
    except Exception as e:
        logging.warning("Gemini identify failed: %s", e)
        raise ApiError("The plant helper couldn't answer right now. You can still fill in the form yourself.", 503)

    if not guess.is_plant:
        return jsonify(is_plant=False)
    return jsonify(
        is_plant=True,
        common_name=guess.common_name[:80],
        kind=guess.kind if guess.kind in KINDS else "plant",
        confidence=guess.confidence if guess.confidence in ("high", "medium", "low") else "low",
        suggested_title=guess.suggested_title[:LIMITS["title"]],
        care_tip=guess.care_tip[:200],
    )


# ---------- API: my swaps ----------

def _iso(d):
    return {k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in d.items()}


@app.get("/api/mine")
def my_swaps():
    user = require_user()
    uid = user["uid"]
    offers = _db.collection("offers")
    listings = [_iso(d.to_dict() | {"id": d.id}) for d in
                _db.collection("listings").where(filter=FieldFilter("ownerUid", "==", uid)).limit(50).stream()]
    received = [_iso(d.to_dict() | {"id": d.id}) for d in
                offers.where(filter=FieldFilter("ownerUid", "==", uid)).limit(100).stream()]
    made = [_iso(d.to_dict() | {"id": d.id}) for d in
            offers.where(filter=FieldFilter("fromUid", "==", uid)).limit(100).stream()]

    # After an accepted swap, both people see each other's email so they can meet up.
    other_uids = {o["fromUid"] for o in received if o["status"] == "accepted"} | \
                 {o["ownerUid"] for o in made if o["status"] == "accepted"}
    emails = {}
    if other_uids:
        refs = [_db.collection("users").document(u) for u in other_uids]
        emails = {s.id: (s.to_dict() or {}).get("email", "") for s in _db.get_all(refs) if s.exists}
    for o in received:
        o["contactEmail"] = emails.get(o["fromUid"], "") if o["status"] == "accepted" else ""
    for o in made:
        o["contactEmail"] = emails.get(o["ownerUid"], "") if o["status"] == "accepted" else ""

    newest_first = lambda x: x.get("createdAt", "")
    return jsonify(listings=sorted(listings, key=newest_first, reverse=True),
                   received=sorted(received, key=newest_first, reverse=True),
                   made=sorted(made, key=newest_first, reverse=True))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)), debug=True)
