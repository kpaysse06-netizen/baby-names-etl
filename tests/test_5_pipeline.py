"""Required case 5 - Complete pipeline: extract -> transform -> load on a fixed
sample produces the expected final output."""

import csv
import json

from pipeline.__main__ import run


def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def test_messy_fixture_produces_exact_expected_output(messy_dir, tmp_path):
    # Input: tests/fixtures/messy (11 rows, 5 invalid, 1 duplicate)
    # Expected: the 5 rows below, worked out by hand
    metrics = run(messy_dir, tmp_path)

    assert read_csv(tmp_path / "names_by_year.csv") == [
        {"year": "2000", "name": "Emma", "sex": "F", "count": "150", "rank": "1", "pct_of_births": "60.0"},
        {"year": "2000", "name": "Ava", "sex": "F", "count": "100", "rank": "2", "pct_of_births": "40.0"},
        {"year": "2000", "name": "Noah", "sex": "M", "count": "80", "rank": "1", "pct_of_births": "100.0"},
        {"year": "2001", "name": "Emma", "sex": "F", "count": "300", "rank": "1", "pct_of_births": "100.0"},
        {"year": "2001", "name": "Noah", "sex": "M", "count": "80", "rank": "1", "pct_of_births": "100.0"},
    ]
    summary = {(r["name"], r["sex"]): r for r in read_csv(tmp_path / "name_summary.csv")}
    assert summary[("Emma", "F")]["total_count"] == "450"
    assert summary[("Emma", "F")]["peak_year"] == "2001"
    assert summary[("Noah", "M")]["peak_year"] == "2000"  # tie 80/80 -> earliest year

    assert {k: metrics[k] for k in ("records_read", "records_rejected",
                                    "duplicates_merged", "records_written")} == {
        "records_read": 11, "records_rejected": 5, "duplicates_merged": 1, "records_written": 5}


def test_sample_run_matches_expected_output_files(sample_dir, expected_output_dir, tmp_path):
    # Input: data/sample -> Expected: identical to data/expected_output/*.csv
    run(sample_dir, tmp_path)
    for name in ("names_by_year.csv", "name_summary.csv"):
        assert read_csv(tmp_path / name) == read_csv(expected_output_dir / name), name


def test_sample_run_writes_metrics_file(sample_dir, tmp_path):
    run(sample_dir, tmp_path)
    metrics = json.loads((tmp_path / "run_metrics.json").read_text())
    assert metrics["records_read"] == 300
    assert metrics["records_rejected"] == 0
    assert metrics["records_written"] == 300
    assert metrics["elapsed_seconds"] >= 0
