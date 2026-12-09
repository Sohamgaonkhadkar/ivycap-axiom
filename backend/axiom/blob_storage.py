"""Private SQLite snapshots with Vercel Blob's conditional-write API."""
from contextlib import contextmanager
import os
import re
import sqlite3
from threading import Lock

import httpx


class WriteConflict(RuntimeError):
    """Another invocation committed changes based on the same snapshot."""


class StorageUnavailable(RuntimeError):
    """Private storage is unconfigured or unavailable."""


class BlobDatabase:
    def __init__(self, token, transport=None, pathname="axiom/demo.sqlite"):
        match = re.fullmatch(r"vercel_blob_rw_([a-zA-Z0-9]+)_.+", token or "")
        if not match:
            raise StorageUnavailable("A private Blob read-write token is required")
        if not re.fullmatch(r"axiom/[a-z0-9_-]+\.sqlite", pathname):
            raise StorageUnavailable("Configure a valid private database path")
        self.pathname = pathname
        self.headers = {"Authorization": f"Bearer {token}"}
        self.store_id = match.group(1)
        self.url = f"https://{self.store_id}.private.blob.vercel-storage.com/{self.pathname}"
        self.client = httpx.Client(transport=transport, timeout=httpx.Timeout(10, connect=4))

    def snapshot(self):
        try:
            response = self.client.get(self.url, headers=self.headers, params={"cache": "0"})
        except httpx.HTTPError as exc:
            raise StorageUnavailable("Could not load the application database") from exc
        if response.status_code == 404:
            return None, None
        etag = response.headers.get("etag")
        if response.status_code != 200 or not etag or not response.content.startswith(b"SQLite format 3\0"):
            raise StorageUnavailable("Could not load the private application database")
        # Blob downloads return a weak form of the same entity tag used by
        # the Blob mutation API, which requires the strong form for ifMatch.
        return response.content, etag.removeprefix("W/")

    def persist(self, content, etag):
        headers = {
            **self.headers,
            "x-api-version": "13",
            "x-vercel-blob-store-id": self.store_id,
            "x-vercel-blob-access": "private",
            "x-add-random-suffix": "0",
            "x-allow-overwrite": "1" if etag else "0",
            "x-content-type": "application/octet-stream",
        }
        if etag:
            headers["x-if-match"] = etag
        try:
            response = self.client.put(
                "https://vercel.com/api/blob/", params={"pathname": self.pathname},
                headers=headers, content=content,
            )
        except httpx.HTTPError as exc:
            raise StorageUnavailable("Could not save changes to the application database") from exc
        if response.is_success:
            return
        if response.status_code in (409, 412):
            raise WriteConflict("The database changed while this request was running")
        if not etag and response.status_code == 400:
            # Blob responds with 400 if an object was created by another cold start.
            concurrent, _ = self.snapshot()
            if concurrent is not None:
                raise WriteConflict("Another invocation initialized the database")
        raise StorageUnavailable("Could not save changes to the private application database")

    @contextmanager
    def connect(self, write=False):
        payload, etag = self.snapshot()
        db = sqlite3.connect(":memory:")
        try:
            if payload is not None:
                db.deserialize(payload)
            db.execute("PRAGMA foreign_keys = ON")
            db.row_factory = sqlite3.Row
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db
            if write:
                db.commit()
                updated = db.serialize()
                if updated != payload:
                    self.persist(updated, etag)
        finally:
            db.close()


_database = None
_database_lock = Lock()


def configured_database():
    global _database
    with _database_lock:
        if _database is None:
            _database = BlobDatabase(os.getenv("BLOB_READ_WRITE_TOKEN"),
                                     pathname=os.getenv("AXIOM_BLOB_PATH", "axiom/demo.sqlite"))
        return _database
