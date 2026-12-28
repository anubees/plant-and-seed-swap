"""Quick tests that need no Google Cloud: Firestore and Storage are replaced by small fakes."""
import os
import sys
from unittest import mock

import pytest

os.environ.setdefault("FIREBASE_PROJECT_ID", "demo-plant")
os.environ.setdefault("FIREBASE_API_KEY", "AIzaTEST")
os.environ.pop("GEMINI_API_KEY", None)
os.environ.pop("PHOTO_BUCKET", None)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "web"))


class FakeSnap:
    def __init__(self, data, id="x"):
        self._data, self.id, self.exists = data, id, data is not None

    def to_dict(self):
        return dict(self._data or {})


class FakeQuery:
    """Answers every board query with one open listing."""

    def where(self, *a, **k):
        return self

    order_by = start_after = where

    def limit(self, n):
        return self

    def stream(self):
        import datetime
        return [FakeSnap({"kind": "seed", "title": "Mint seeds", "description": "Easy to grow",
                          "wants": "Basil", "neighborhood": "Elm St", "status": "open",
                          "ownerName": "Dana", "createdAt": datetime.datetime(2026, 12, 1)}, "s1")]

    def document(self, key):
        doc = mock.MagicMock()
        doc.get.return_value = FakeSnap(None, key)
        return doc


class FakeDB:
    def collection(self, name):
        return FakeQuery()


@pytest.fixture(scope="session")
def main():
    with mock.patch("google.cloud.firestore.Client", return_value=FakeDB()):
        import main as app_module
    return app_module


@pytest.fixture
def client(main):
    return main.app.test_client()
