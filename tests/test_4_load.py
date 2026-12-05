"""Required case 4 - Loading: the saved database and CSV files contain the expected fields and values."""

import csv
import sqlite3

import pytest

from pipeline.load import load

RANKED = [
    {"year": 2000, "name": "Emma", "sex": "F", "count": 150, "rank": 1, "pct_of_births": 60.0},
    {"year": 2000, "name": "Ava", "sex": "F", "count": 100, "rank": 2, "pct_of_births": 40.0},
]
SUMMARY = [
    {"name": "Ava", "sex": "F", "total_count": 100, "first_year": 2000, "last_year": 2000,
     "peak_year": 2000, "peak_count": 100, "years_present": 1},
    {"name": "Emma", "sex": "F", "total_count": 150, "first_year": 2000, "last_year": 2000,
     "peak_year": 2000, "peak_count": 150, "years_present": 1},
]


@pytest.fixture
def output_dir(tmp_path):
    out = tmp_path / "output"
    load(RANKED, SUMMARY, out)
    return out


def test_load_creates_database_and_csv_files(output_dir):
    names = sorted(p.name for p in output_dir.iterdir())
    assert names == ["baby_names.db", "name_summary.csv", "names_by_year.csv"]


def test_database_table_has_expected_columns_and_values(output_dir):
    with sqlite3.connect(output_dir / "baby_names.db") as conn:
        columns = [row[1] for row in conn.execute("PRAGMA table_info(names_by_year)")]
        rows = conn.execute("SELECT * FROM names_by_year ORDER BY rank").fetchall()
    assert columns == ["year", "name", "sex", "count", "rank", "pct_of_births"]
    assert rows == [(2000, "Emma", "F", 150, 1, 60.0), (2000, "Ava", "F", 100, 2, 40.0)]


def test_database_summary_table_has_expected_values(output_dir):
    with sqlite3.connect(output_dir / "baby_names.db") as conn:
        rows = conn.execute("SELECT name, total_count, peak_year FROM name_summary "
                            "ORDER BY name").fetchall()
    assert rows == [("Ava", 100, 2000), ("Emma", 150, 2000)]


def test_csv_has_expected_header_and_values(output_dir):
    with (output_dir / "names_by_year.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert list(rows[0]) == ["year", "name", "sex", "count", "rank", "pct_of_births"]
    assert rows[0] == {"year": "2000", "name": "Emma", "sex": "F", "count": "150",
                       "rank": "1", "pct_of_births": "60.0"}


def test_loading_twice_replaces_data_instead_of_duplicating(output_dir):
    load(RANKED, SUMMARY, output_dir)
    with sqlite3.connect(output_dir / "baby_names.db") as conn:
        assert conn.execute("SELECT COUNT(*) FROM names_by_year").fetchone()[0] == 2
