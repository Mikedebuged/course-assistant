"""Tests for loading the index from S3, using a fake client so they never call AWS."""
from pathlib import Path

from assistant import api
from assistant.index import Index
from assistant.storage import download_index
from tests.test_index import FakeEmbedder, make_chunks


class FakeS3:
    """Stands in for S3: 'downloads' by copying from a local folder."""
    def __init__(self, folder: Path):
        self.folder = folder
        self.buckets = []

    def download_file(self, bucket, key, target):
        self.buckets.append(bucket)
        Path(target).write_bytes((self.folder / key).read_bytes())


def test_download_index_gives_a_loadable_index(tmp_path):
    Index.build(make_chunks(), FakeEmbedder()).save(tmp_path / "s3" / "index")
    client = FakeS3(tmp_path / "s3")
    download_index("my-bucket", tmp_path / "copy", client)
    assert Index.load(tmp_path / "copy").chunks == make_chunks()
    assert client.buckets == ["my-bucket", "my-bucket"]


def test_load_index_uses_s3_only_when_a_bucket_is_set(tmp_path, monkeypatch):
    saved = Index.build(make_chunks(), FakeEmbedder())
    saved.save(tmp_path)
    calls = []

    def fake_download(bucket, folder):
        calls.append(bucket)
        saved.save(folder)

    monkeypatch.setattr(api, "INDEX_FOLDER", tmp_path)
    monkeypatch.setattr(api, "download_index", fake_download)
    monkeypatch.delenv("INDEX_BUCKET", raising=False)
    assert api.load_index().chunks == make_chunks()
    assert calls == []
    monkeypatch.setenv("INDEX_BUCKET", "my-bucket")
    assert api.load_index().chunks == make_chunks()
    assert calls == ["my-bucket"]