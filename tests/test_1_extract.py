"""Required case 1 - Extraction: a known input produces the expected records and fields."""

import zipfile

import pytest

from pipeline.extract import extract


def test_known_input_produces_expected_records(messy_dir):
    # Input: 9 non-blank lines in yob2000.txt + 2 lines in yob2001.txt
    # Expected: 11 records; the first one matches the first line of yob2000.txt
    records = list(extract(messy_dir))
    assert len(records) == 11
    assert records[0] == {"year": 2000, "name": "Emma", "sex": "F", "count": "100"}
    assert records[-1] == {"year": 2001, "name": "Noah", "sex": "M", "count": "80"}


def test_every_record_has_expected_fields(messy_dir):
    for record in list(extract(messy_dir)):
        assert set(record) == {"year", "name", "sex", "count"}


def test_year_comes_from_file_name_and_other_files_are_ignored(messy_dir):
    # notes.txt is in the same folder but is not a yobYYYY.txt file
    records = list(extract(messy_dir))
    assert {r["year"] for r in records} == {2000, 2001}
    assert all(r["name"] != "not a data file" for r in records)


def test_zip_gives_same_records_as_folder(messy_dir, tmp_path):
    # Input: the same files packed into names.zip, as SSA distributes them
    zip_path = tmp_path / "names.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        for path in messy_dir.glob("*.txt"):
            zf.write(path, path.name)
    assert list(extract(zip_path)) == list(extract(messy_dir))


def test_sample_data_has_expected_shape(sample_dir):
    # Input: data/sample has the top 50 names per sex for 2021-2023
    # Expected: 3 years x 2 sexes x 50 names = 300 records
    records = list(extract(sample_dir))
    assert len(records) == 300
    assert {r["year"] for r in records} == {2021, 2022, 2023}


def test_missing_source_raises_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        extract(tmp_path / "does-not-exist")


def test_folder_without_yob_files_raises_clear_error(tmp_path):
    with pytest.raises(ValueError, match="No yobYYYY.txt data"):
        list(extract(tmp_path))


def test_file_that_is_not_folder_or_zip_raises_clear_error(tmp_path):
    bad = tmp_path / "names.csv"
    bad.write_text("Emma,F,100\n")
    with pytest.raises(ValueError, match="directory or a .zip"):
        extract(bad)
