import httpx
import pytest

from backend.axiom.blob_storage import BlobDatabase, WriteConflict


def test_private_snapshots_persist_and_reject_conflicting_writes():
    content, version = None, 0

    def storage(request):
        nonlocal content, version
        assert request.headers["authorization"] == "Bearer vercel_blob_rw_test_token"
        if request.method == "GET":
            assert request.url.host == "test.private.blob.vercel-storage.com"
            assert request.url.params["cache"] == "0"
            if content is None:
                return httpx.Response(404)
            return httpx.Response(200, content=content, headers={"etag": f'W/"{version}"'})
        assert request.url.host == "vercel.com"
        assert request.headers["x-vercel-blob-access"] == "private"
        expected = request.headers.get("x-if-match")
        if content is not None and expected != f'"{version}"':
            return httpx.Response(412)
        content = request.content
        version += 1
        return httpx.Response(200, json={"etag": str(version)})

    database = BlobDatabase("vercel_blob_rw_test_token", transport=httpx.MockTransport(storage))
    with database.connect(write=True) as db:
        db.execute("CREATE TABLE records (name TEXT)")
    with pytest.raises(WriteConflict):
        with database.connect(write=True) as old:
            with database.connect(write=True) as new:
                new.execute("INSERT INTO records VALUES ('authoritative')")
            old.execute("INSERT INTO records VALUES ('stale')")
    with database.connect() as db:
        assert [row["name"] for row in db.execute("SELECT * FROM records")] == ["authoritative"]
    assert version == 2
