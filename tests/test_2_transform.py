"""Required case 2 - Transformation: the transformations produce specific, correct values."""

from pipeline.extract import extract
from pipeline.transform import add_rank_and_share, clean_records, summarize_names, transform


def rec(year, name, sex, count):
    return {"year": year, "name": name, "sex": sex, "count": count}


def test_count_is_converted_from_text_to_int():
    # Input: count " 42 " as text -> Expected: integer 42
    cleaned = clean_records([rec(2000, "Noah", "M", " 42 ")]).records
    assert cleaned == [rec(2000, "Noah", "M", 42)]


def test_names_are_trimmed_and_capitalized_then_duplicates_merged():
    # Input: "Emma" (100) and "  emma " (50) in the same year
    # Expected: one row "Emma" with count 150
    cleaned = clean_records([rec(2000, "Emma", "F", "100"),
                             rec(2000, "  emma ", "f", "50")]).records
    assert cleaned == [rec(2000, "Emma", "F", 150)]


def test_same_name_with_different_sex_stays_separate():
    cleaned = clean_records([rec(2000, "Avery", "F", "10"),
                             rec(2000, "Avery", "M", "5")]).records
    assert cleaned == [rec(2000, "Avery", "F", 10), rec(2000, "Avery", "M", 5)]


def test_rank_and_pct_of_births_are_calculated_per_year_and_sex():
    # Input: 2000 girls Emma 300, Ava 100; 2000 boys Noah 50
    # Expected: Emma rank 1 (75%), Ava rank 2 (25%), Noah rank 1 (100%)
    ranked = add_rank_and_share([rec(2000, "Ava", "F", 100), rec(2000, "Emma", "F", 300),
                                 rec(2000, "Noah", "M", 50)])
    assert ranked == [
        {**rec(2000, "Emma", "F", 300), "rank": 1, "pct_of_births": 75.0},
        {**rec(2000, "Ava", "F", 100), "rank": 2, "pct_of_births": 25.0},
        {**rec(2000, "Noah", "M", 50), "rank": 1, "pct_of_births": 100.0},
    ]


def test_tied_counts_share_a_rank():
    # Input: Ava 100, Emma 100, Mia 50 -> Expected ranks 1, 1, 3
    ranked = add_rank_and_share([rec(2000, "Ava", "F", 100), rec(2000, "Emma", "F", 100),
                                 rec(2000, "Mia", "F", 50)])
    assert [(r["name"], r["rank"]) for r in ranked] == [("Ava", 1), ("Emma", 1), ("Mia", 3)]


def test_summary_has_totals_and_peak_year():
    # Input: Emma 100 (2000), 300 (2001), 300 (2002)
    # Expected: total 700, peak 300 in 2001 (ties go to the earliest year)
    summary = summarize_names([rec(2000, "Emma", "F", 100), rec(2001, "Emma", "F", 300),
                               rec(2002, "Emma", "F", 300)])
    assert summary == [{
        "name": "Emma", "sex": "F", "total_count": 700,
        "first_year": 2000, "last_year": 2002,
        "peak_year": 2001, "peak_count": 300, "years_present": 3,
    }]


def test_pct_of_births_sums_to_100_for_each_year_and_sex(sample_dir):
    totals = {}
    for r in transform(extract(sample_dir)).ranked:
        key = (r["year"], r["sex"])
        totals[key] = totals.get(key, 0) + r["pct_of_births"]
    assert len(totals) == 6
    for total in totals.values():
        assert abs(total - 100) < 0.01
