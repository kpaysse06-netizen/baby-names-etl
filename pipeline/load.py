"""Load: write transformed data to the output directory.

Writes the same two tables twice:
- baby_names.db       SQLite database (tables names_by_year and name_summary)
- names_by_year.csv   CSV copy of names_by_year
- name_summary.csv    CSV copy of name_summary

Tables and files are replaced on every run, so the pipeline is idempotent:
running it twice gives the same result as running it once.
"""

import csv
import sqlite3
from pathlib import Path

DB_NAME = "baby_names.db"

NAMES_BY_YEAR_COLUMNS = ["year", "name", "sex", "count", "rank", "pct_of_births"]
NAME_SUMMARY_COLUMNS = ["name", "sex", "total_count", "first_year", "last_year",
                        "peak_year", "peak_count", "years_present"]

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


def load_sqlite(ranked: list[dict], summary: list[dict], db_path: Path) -> None:
    """Write both tables to a SQLite database, replacing any existing tables."""
    conn = sqlite3.connect(db_path)
    try:
        with conn:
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
    finally:
        conn.close()


def load_csv(rows: list[dict], columns: list[str], csv_path: Path) -> None:
    """Write rows to a CSV file with a header, in the given column order."""
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def load(ranked: list[dict], summary: list[dict], output_dir: Path) -> dict[str, Path]:
    """Write the database and CSV files to `output_dir`. Returns their paths."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "db": output_dir / DB_NAME,
        "names_by_year": output_dir / "names_by_year.csv",
        "name_summary": output_dir / "name_summary.csv",
    }
    load_sqlite(ranked, summary, paths["db"])
    load_csv(ranked, NAMES_BY_YEAR_COLUMNS, paths["names_by_year"])
    load_csv(summary, NAME_SUMMARY_COLUMNS, paths["name_summary"])
    return paths
