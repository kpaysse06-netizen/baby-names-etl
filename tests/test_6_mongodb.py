"""Optional MongoDB load: settings come from environment variables, and the
collections get exactly the transformed rows. Uses a fake client, so no
database or credentials are needed to run these tests."""

import pytest

from pipeline.__main__ import run
from pipeline.load_mongodb import get_mongodb_settings, load_mongodb


class FakeCollection:
    def __init__(self):
        self.docs = []
        self.indexes = []

    def delete_many(self, query):
        assert query == {}
        self.docs = []

    def insert_many(self, docs, ordered=True):
        for doc in docs:
            doc["_id"] = len(self.docs)  # like pymongo, add an _id to each inserted dict
            self.docs.append(doc)

    def create_index(self, keys):
        self.indexes.append(keys)


class FakeClient:
    def __init__(self):
        self.dbs = {}

    def __getitem__(self, name):
        return self.dbs.setdefault(name, {"names_by_year": FakeCollection(),
                                          "name_summary": FakeCollection()})


RANKED = [{"year": 2000, "name": "Emma", "sex": "F", "count": 150, "rank": 1, "pct_of_births": 60.0}]
SUMMARY = [{"name": "Emma", "sex": "F", "total_count": 150, "first_year": 2000, "last_year": 2000,
            "peak_year": 2000, "peak_count": 150, "years_present": 1}]


def test_no_url_means_mongodb_is_skipped():
    assert get_mongodb_settings({}) is None


def test_settings_are_read_from_environment_variables():
    env = {"MONGODB_ATLAS_URL": "mongodb+srv://example.net",
           "MONGODB_ATLAS_USER": "etl", "MONGODB_ATLAS_PWD": "secret"}
    assert get_mongodb_settings(env) == {"url": "mongodb+srv://example.net", "user": "etl",
                                         "password": "secret", "database": "baby_names"}


def test_url_without_user_or_password_raises_clear_error():
    with pytest.raises(ValueError, match="MONGODB_ATLAS_USER, MONGODB_ATLAS_PWD"):
        get_mongodb_settings({"MONGODB_ATLAS_URL": "mongodb+srv://example.net"})


def test_load_writes_expected_documents_and_replaces_old_ones():
    client = FakeClient()
    client["baby_names"]["names_by_year"].docs = [{"stale": True}]

    written = load_mongodb(RANKED, SUMMARY, client, "baby_names")

    db = client["baby_names"]
    assert written == 2
    assert [{k: v for k, v in d.items() if k != "_id"} for d in db["names_by_year"].docs] == RANKED
    assert db["name_summary"].docs[0]["total_count"] == 150
    assert "_id" not in RANKED[0]  # the pipeline's own rows are not modified


def test_pipeline_loads_mongodb_when_settings_are_given(sample_dir, tmp_path, monkeypatch):
    client = FakeClient()
    monkeypatch.setattr("pipeline.load_mongodb.connect", lambda settings: client)
    client.close = lambda: None

    metrics = run(sample_dir, tmp_path, {"database": "baby_names"})

    assert metrics["mongodb_documents_written"] == 300 + 108
    assert len(client["baby_names"]["names_by_year"].docs) == 300
    assert (tmp_path / "names_by_year.csv").exists()  # file output still written


def test_pipeline_without_settings_skips_mongodb(sample_dir, tmp_path):
    assert run(sample_dir, tmp_path)["mongodb_documents_written"] is None
