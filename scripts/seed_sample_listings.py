"""Add a few sample listings so the B1 board has something to show.

Run in Cloud Shell as yourself (not as a service account):
    pip install --user google-cloud-firestore
    python3 scripts/seed_sample_listings.py
Safe to re-run: it overwrites the same five sample documents.
"""
import os
from datetime import datetime, timedelta, timezone

from google.cloud import firestore

db = firestore.Client(project=os.environ.get("PROJECT_ID", "plant-and-seed-swap"))
now = datetime.now(timezone.utc)
samples = [
    ("sample-1", "seed", "Cherokee Purple tomato seeds", "About 30 seeds saved from this summer.", "Pepper seeds"),
    ("sample-2", "cutting", "Pothos cuttings", "Three rooted cuttings in water, ready to pot.", "Any herb"),
    ("sample-3", "plant", "Mint in a 4-inch pot", "Spreads fast, so it's best in a container.", "Basil or thyme"),
    ("sample-4", "seed", "Zinnia mix", "Bright mixed colors, easy for beginners.", "Sunflower seeds"),
    ("sample-5", "cutting", "Spider plant babies", "Five plantlets with little roots.", ""),
]
for i, (doc_id, kind, title, desc, wants) in enumerate(samples):
    db.collection("listings").document(doc_id).set({
        "ownerUid": "sample", "kind": kind, "title": title, "description": desc,
        "wants": wants, "neighborhood": "Sample street", "status": "open",
        "createdAt": now - timedelta(hours=i),
    })
    print("wrote", doc_id)
