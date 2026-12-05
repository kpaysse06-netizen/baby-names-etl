"""Transform: clean raw records, rank names within each year, and build a summary."""

from collections import defaultdict

VALID_SEXES = {"F", "M"}


def clean_records(raw: list[dict]) -> list[dict]:
    """Validate and normalize raw records.

    - names are stripped and capitalized ("  olivia " -> "Olivia")
    - sex must be F or M (case-insensitive)
    - count must be a positive integer
    - invalid rows are dropped
    - duplicate (year, name, sex) rows are merged by summing counts
    """
    merged = defaultdict(int)
    for rec in raw:
        name = str(rec.get("name", "")).strip()
        sex = str(rec.get("sex", "")).strip().upper()
        try:
            count = int(str(rec.get("count", "")).strip())
        except ValueError:
            continue
        if not name.isalpha() or sex not in VALID_SEXES or count <= 0:
            continue
        merged[(int(rec["year"]), name.capitalize(), sex)] += count

    return [
        {"year": year, "name": name, "sex": sex, "count": count}
        for (year, name, sex), count in sorted(merged.items())
    ]


def add_rank_and_share(records: list[dict]) -> list[dict]:
    """Add `rank` (1 = most popular, ties share a rank) and `pct_of_births`
    (percent of that year's births for that sex) to each record."""
    groups = defaultdict(list)
    for rec in records:
        groups[(rec["year"], rec["sex"])].append(rec)

    result = []
    for key in sorted(groups):
        group = sorted(groups[key], key=lambda r: (-r["count"], r["name"]))
        total = sum(r["count"] for r in group)
        rank, prev_count = 0, None
        for position, rec in enumerate(group, start=1):
            if rec["count"] != prev_count:
                rank, prev_count = position, rec["count"]
            result.append({
                **rec,
                "rank": rank,
                "pct_of_births": round(rec["count"] / total * 100, 4),
            })
    return result


def summarize_names(records: list[dict]) -> list[dict]:
    """One row per (name, sex) with totals across all years."""
    by_name = defaultdict(list)
    for rec in records:
        by_name[(rec["name"], rec["sex"])].append(rec)

    summary = []
    for (name, sex), recs in sorted(by_name.items()):
        years = [r["year"] for r in recs]
        # Highest count wins; ties go to the earliest year.
        peak = min(recs, key=lambda r: (-r["count"], r["year"]))
        summary.append({
            "name": name,
            "sex": sex,
            "total_count": sum(r["count"] for r in recs),
            "first_year": min(years),
            "last_year": max(years),
            "peak_year": peak["year"],
            "peak_count": peak["count"],
            "years_present": len(set(years)),
        })
    return summary


def transform(raw: list[dict]) -> tuple[list[dict], list[dict]]:
    """Run the full transform. Returns (ranked yearly records, name summary)."""
    ranked = add_rank_and_share(clean_records(raw))
    return ranked, summarize_names(ranked)
