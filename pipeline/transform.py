"""Transform: clean raw records, rank names within each year, and build a summary."""

import logging
import sys
from collections import defaultdict
from collections.abc import Iterable
from typing import NamedTuple

VALID_SEXES = {"F", "M"}

log = logging.getLogger(__name__)


class CleanResult(NamedTuple):
    records: list[dict]  # valid records, duplicates merged
    read: int            # number of input rows read
    rejected: int        # number of invalid input rows that were dropped


class TransformResult(NamedTuple):
    ranked: list[dict]   # one row per (year, name, sex), with rank and pct_of_births
    summary: list[dict]  # one row per (name, sex)
    read: int            # number of input rows read
    rejected: int        # number of invalid input rows that were dropped


def parse_record(rec: dict) -> dict | None:
    """Validate and normalize one raw record. Returns None if it is invalid.

    - names are stripped and capitalized ("  olivia " -> "Olivia") and must
      contain only letters
    - sex must be F or M (case-insensitive)
    - count must be a positive integer
    """
    name = str(rec.get("name", "")).strip()
    sex = str(rec.get("sex", "")).strip().upper()
    try:
        count = int(str(rec.get("count", "")).strip())
    except ValueError:
        return None
    if not name.isalpha() or sex not in VALID_SEXES or count <= 0:
        return None
    # intern() stores each distinct name once, which saves memory on the full
    # dataset where the same names repeat across 140+ years.
    return {"year": int(rec["year"]), "name": sys.intern(name.capitalize()),
            "sex": sex, "count": count}


def clean_records(raw: Iterable[dict]) -> CleanResult:
    """Parse every raw record, drop invalid ones, and merge duplicate
    (year, name, sex) rows by summing their counts.

    `raw` can be a list or a generator; it is read once, row by row.
    Records come back sorted by year, name, sex.
    """
    merged = {}
    read = rejected = 0
    for rec in raw:
        read += 1
        parsed = parse_record(rec)
        if parsed is None:
            rejected += 1
            log.warning("Rejected invalid row: %s", rec)
            continue
        key = (parsed["year"], parsed["name"], parsed["sex"])
        if key in merged:
            merged[key]["count"] += parsed["count"]
        else:
            merged[key] = parsed

    cleaned = [merged[key] for key in sorted(merged)]
    return CleanResult(cleaned, read, rejected)


def add_rank_and_share(records: list[dict]) -> list[dict]:
    """Add `rank` (1 = most popular, ties share a rank) and `pct_of_births`
    (percent of that year's births for that sex) to each record.

    The fields are added to the given dicts in place (no copies, so the full
    2-million-row dataset fits in a small container). Returns the records
    ordered by year, sex, and rank.
    """
    groups = defaultdict(list)
    for rec in records:
        groups[(rec["year"], rec["sex"])].append(rec)

    result = []
    for key in sorted(groups):
        group = groups.pop(key)
        group.sort(key=lambda r: (-r["count"], r["name"]))
        total = sum(r["count"] for r in group)
        rank, prev_count = 0, None
        for position, rec in enumerate(group, start=1):
            if rec["count"] != prev_count:
                rank, prev_count = position, rec["count"]
            rec["rank"] = rank
            rec["pct_of_births"] = round(rec["count"] / total * 100, 4)
        result.extend(group)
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


def transform(raw: Iterable[dict]) -> TransformResult:
    """Run the full transform: clean, rank, and summarize."""
    cleaned = clean_records(raw)
    ranked = add_rank_and_share(cleaned.records)
    return TransformResult(ranked, summarize_names(ranked), cleaned.read, cleaned.rejected)
