import zipfile

import pytest

from pipeline.extract import extract


def test_extract_reads_year_from_filename(messy_dir):
    records = extract(messy_dir)
    assert {r["year"] for r in records} == {2000, 2001}


def test_extract_ignores_non_yob_files(messy_dir):
    records = extract(messy_dir)
    assert all(r["name"] != "not a data file" for r in records)


def test_extract_keeps_raw_values_as_strings(messy_dir):
    first = extract(messy_dir)[0]
    assert first == {"year": 2000, "name": "Emma", "sex": "F", "count": "100"}


def test_extract_from_zip_matches_directory(messy_dir, tmp_path_factory):
    zip_path = tmp_path_factory.mktemp("zip") / "names.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        for path in messy_dir.glob("*.txt"):
            zf.write(path, path.name)
    assert extract(zip_path) == extract(messy_dir)


def test_extract_sample_data(sample_dir):
    records = extract(sample_dir)
    assert len(records) > 0
    assert all(r["sex"] in {"F", "M"} for r in records)


def test_extract_missing_source_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        extract(tmp_path / "does-not-exist")


def test_extract_empty_directory_raises(tmp_path):
    with pytest.raises(ValueError):
        extract(tmp_path)
