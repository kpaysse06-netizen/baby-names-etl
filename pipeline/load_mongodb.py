"""Optional load step: copy the transformed tables into MongoDB (e.g. MongoDB Atlas).

Runs only when MONGODB_ATLAS_URL is set. Credentials come from environment
variables, never from the code or the image (see .env.example):

    MONGODB_ATLAS_URL   connection string, e.g. mongodb+srv://cluster0.xxxxx.mongodb.net
    MONGODB_ATLAS_USER  database user
    MONGODB_ATLAS_PWD   database password
    MONGODB_DATABASE    database name (optional, default "baby_names")

Each run replaces the contents of the two collections, so it is idempotent.
"""

import logging
import os

log = logging.getLogger(__name__)

DEFAULT_DATABASE = "baby_names"


def get_mongodb_settings(environ=os.environ) -> dict | None:
    """Return connection settings from environment variables, or None if
    MONGODB_ATLAS_URL is not set (MongoDB loading is then skipped)."""
    url = environ.get("MONGODB_ATLAS_URL")
    if not url:
        return None
    missing = [name for name in ("MONGODB_ATLAS_USER", "MONGODB_ATLAS_PWD") if not environ.get(name)]
    if missing:
        raise ValueError(f"MONGODB_ATLAS_URL is set but {', '.join(missing)} is not")
    return {
        "url": url,
        "user": environ["MONGODB_ATLAS_USER"],
        "password": environ["MONGODB_ATLAS_PWD"],
        "database": environ.get("MONGODB_DATABASE") or DEFAULT_DATABASE,
    }


def connect(settings: dict):
    """Return a pymongo client. Close it with client.close() when done."""
    from pymongo import MongoClient  # imported here so the file-only pipeline doesn't need it

    return MongoClient(
        settings["url"],
        username=settings["user"],
        password=settings["password"],
        serverSelectionTimeoutMS=10000,  # fail after 10 s instead of 30 s
    )


def _replace_collection(collection, rows: list[dict]) -> int:
    collection.delete_many({})
    if not rows:
        return 0
    # Insert copies: insert_many adds an _id field to every document it is given.
    collection.insert_many((dict(row) for row in rows), ordered=False)
    return len(rows)


def load_mongodb(ranked: list[dict], summary: list[dict], client, database: str) -> int:
    """Replace the names_by_year and name_summary collections in `database`.

    Returns the number of documents written.
    """
    db = client[database]
    written = _replace_collection(db["names_by_year"], ranked)
    written += _replace_collection(db["name_summary"], summary)
    db["names_by_year"].create_index([("name", 1), ("sex", 1), ("year", 1)])
    log.info("Loaded %d documents into MongoDB database %r", written, database)
    return written
