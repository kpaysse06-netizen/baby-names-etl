from pipeline.extract import extract
from pipeline.transform import (
    add_rank_and_share,
    clean_records,
    summarize_names,
    transform,
)


def rec(year, name, sex, count):
    return {"year": year, "name": name, "sex": sex, "count": count}


def test_clean_drops_invalid_rows(messy_dir):
    cleaned = clean_records(extract(messy_dir))
    names = {r["name"] for r in cleaned}
    assert names == {"Emma", "Noah", "Ava"}


def test_clean_normalizes_and_merges_duplicates():
    cleaned = clean_records([rec(2000, "Emma", "F", "100"),
                             rec(2000, "  emma ", "f", "50")])
    assert cleaned == [rec(2000, "Emma", "F", 150)]


def test_clean_casts_count_to_int():
    cleaned = clean_records([rec(2000, "Noah", "M", " 42 ")])
    assert cleaned[0]["count"] == 42


def test_same_name_different_sex_kept_separate():
    cleaned = clean_records([rec(2000, "Avery", "F", "10"),
                             rec(2000, "Avery", "M", "5")])
    assert len(cleaned) == 2


def test_rank_is_per_year_and_sex():
    ranked = add_rank_and_share([
        rec(2000, "Emma", "F", 300), rec(2000, "Ava", "F", 100),
        rec(2000, "Noah", "M", 50),
        rec(2001, "Ava", "F", 500), rec(2001, "Emma", "F", 200),
    ])
    ranks = {(r["year"], r["name"]): r["rank"] for r in ranked}
    assert ranks == {(2000, "Emma"): 1, (2000, "Ava"): 2, (2000, "Noah"): 1,
                     (2001, "Ava"): 1, (2001, "Emma"): 2}


def test_ties_share_rank():
    ranked = add_rank_and_share([
        rec(2000, "Ava", "F", 100), rec(2000, "Emma", "F", 100),
        rec(2000, "Mia", "F", 50),
    ])
    assert [(r["name"], r["rank"]) for r in ranked] == [
        ("Ava", 1), ("Emma", 1), ("Mia", 3)]


def test_pct_of_births_sums_to_100_per_group(sample_dir):
    ranked, _ = transform(extract(sample_dir))
    totals = {}
    for r in ranked:
        key = (r["year"], r["sex"])
        totals[key] = totals.get(key, 0) + r["pct_of_births"]
    for total in totals.values():
        assert abs(total - 100) < 0.01


def test_summary_peak_year_and_totals():
    summary = summarize_names([
        rec(2000, "Emma", "F", 100), rec(2001, "Emma", "F", 300),
        rec(2002, "Emma", "F", 300),
    ])
    assert summary == [{
        "name": "Emma", "sex": "F", "total_count": 700,
        "first_year": 2000, "last_year": 2002,
        "peak_year": 2001, "peak_count": 300, "years_present": 3,
    }]


def test_transform_end_to_end(messy_dir):
    ranked, summary = transform(extract(messy_dir))
    emma_2000 = next(r for r in ranked if r["year"] == 2000 and r["name"] == "Emma")
    assert emma_2000["count"] == 150
    assert emma_2000["rank"] == 1
    assert {(s["name"], s["sex"]) for s in summary} == {
        ("Emma", "F"), ("Ava", "F"), ("Noah", "M")}
