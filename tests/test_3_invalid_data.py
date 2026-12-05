"""Required case 3 - Invalid or missing data: invalid rows are rejected and counted."""

import pytest

from pipeline.extract import extract
from pipeline.transform import clean_records, parse_record


@pytest.mark.parametrize("raw, reason", [
    ({"year": 2000, "name": "Liam", "sex": "M", "count": ""}, "missing count"),
    ({"year": 2000, "name": "Liam", "sex": "M", "count": "abc"}, "non-numeric count"),
    ({"year": 2000, "name": "Liam", "sex": "M", "count": "0"}, "zero count"),
    ({"year": 2000, "name": "Liam", "sex": "M", "count": "-5"}, "negative count"),
    ({"year": 2000, "name": "", "sex": "M", "count": "10"}, "missing name"),
    ({"year": 2000, "name": "Bad1", "sex": "F", "count": "10"}, "digit in name"),
    ({"year": 2000, "name": "Zed", "sex": "X", "count": "10"}, "invalid sex"),
    ({"year": 2000, "name": "Zed", "sex": "", "count": "10"}, "missing sex"),
])
def test_invalid_record_is_rejected(raw, reason):
    # Expected: parse_record returns None (the row is rejected), for every reason above
    assert parse_record(raw) is None, reason


def test_valid_record_is_accepted():
    assert parse_record({"year": 2000, "name": "Liam", "sex": "m", "count": "7"}) == \
        {"year": 2000, "name": "Liam", "sex": "M", "count": 7}


def test_messy_file_rejects_exactly_the_five_bad_rows(messy_dir):
    # Input: tests/fixtures/messy (see conftest.py for each row)
    # Expected: Bad1, Zed, Liam (abc), Mia (0), Short (missing count) rejected; others kept
    result = clean_records(extract(messy_dir))
    assert result.read == 11
    assert result.rejected == 5
    assert {r["name"] for r in result.records} == {"Emma", "Noah", "Ava"}


def test_rejected_rows_are_logged(messy_dir, caplog):
    clean_records(extract(messy_dir))
    rejected_logs = [r for r in caplog.records if "Rejected invalid row" in r.getMessage()]
    assert len(rejected_logs) == 5
