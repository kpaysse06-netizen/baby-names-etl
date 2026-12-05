"""Load: write transformed data into a SQLite database.

Tables are dropped and recreated on every run, so the pipeline is
idempotent: running it twice gives the same result as running it once.
"""

import sqlite3
from pathlib import Path

SCHEMA = """
DROP TABLE IF EXISTS names_by_year;
DROP TABLE IF EXISTS name_summary;

CREATE TABLE names_by_year (
    year          INTEGER NOT NULL,
    name          TEXT    NOT NULL,
    sex           TEXT    NOT NULL CHECK (sex IN ('F', 'M')),
    count         INTEGER NOT NULL CHECK (count > 0),
    rank          INTEGER NOT NULL,
    pct_of_births REAL    NOT NULL,
    PRIMARY KEY (year, name, sex)
);

CREATE TABLE name_summary (
    name          TEXT    NOT NULL,
    sex           TEXT    NOT NULL,
    total_count   INTEGER NOT NULL,
    first_year    INTEGER NOT NULL,
    last_year     INTEGER NOT NULL,
    peak_year     INTEGER NOT NULL,
    peak_count    INTEGER NOT NULL,
    years_present INTEGER NOT NULL,
    PRIMARY KEY (name, sex)
);

CREATE INDEX idx_names_by_year_name ON names_by_year (name);
"""


def load(ranked: list[dict], summary: list[dict], db_path: Path) -> None:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.executescript(SCHEMA)
        conn.executemany(
            "INSERT INTO names_by_year VALUES "
            "(:year, :name, :sex, :count, :rank, :pct_of_births)",
            ranked,
        )
        conn.executemany(
            "INSERT INTO name_summary VALUES "
            "(:name, :sex, :total_count, :first_year, :last_year, "
            ":peak_year, :peak_count, :years_present)",
            summary,
        )
    conn.close()
