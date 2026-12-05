"""Run the pipeline end to end: python -m pipeline [--source PATH] [--db PATH]"""

import argparse
import logging
from pathlib import Path

from pipeline.extract import extract
from pipeline.load import load
from pipeline.transform import transform

log = logging.getLogger("pipeline")


def run(source: Path, db_path: Path) -> dict:
    raw = extract(source)
    log.info("Extracted %d raw rows from %s", len(raw), source)

    ranked, summary = transform(raw)
    log.info("Transformed into %d yearly rows and %d name summaries",
             len(ranked), len(summary))

    load(ranked, summary, db_path)
    log.info("Loaded into %s", db_path)
    return {"raw": len(raw), "ranked": len(ranked), "summary": len(summary)}


def main() -> None:
    parser = argparse.ArgumentParser(description="SSA baby names ETL pipeline")
    parser.add_argument("--source", type=Path, default=Path("data/sample"),
                        help="Directory of yobYYYY.txt files or names.zip")
    parser.add_argument("--db", type=Path, default=Path("output/baby_names.db"),
                        help="SQLite database to write")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    run(args.source, args.db)


if __name__ == "__main__":
    main()
