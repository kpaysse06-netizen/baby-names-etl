"""Run the pipeline end to end: python -m pipeline [--source PATH] [--output DIR]"""

import argparse
import json
import logging
import time
from pathlib import Path

from pipeline.extract import extract
from pipeline.load import load
from pipeline.transform import transform

log = logging.getLogger("pipeline")


def run(source: Path, output_dir: Path) -> dict:
    """Extract from `source`, transform, and load into `output_dir`.

    Returns run metrics, which are also logged and saved as run_metrics.json.
    """
    start = time.perf_counter()

    # extract() yields rows lazily; transform() consumes them as they are read.
    result = transform(extract(source))
    log.info("Extracted %d raw rows from %s", result.read, source)
    log.info("Transformed into %d yearly rows and %d name summaries (%d rows rejected)",
             len(result.ranked), len(result.summary), result.rejected)

    paths = load(result.ranked, result.summary, output_dir)
    log.info("Loaded into %s", ", ".join(str(p) for p in paths.values()))

    metrics = {
        "source": str(source),
        "records_read": result.read,
        "records_rejected": result.rejected,
        "duplicates_merged": result.read - result.rejected - len(result.ranked),
        "records_written": len(result.ranked),
        "summary_rows_written": len(result.summary),
        "elapsed_seconds": round(time.perf_counter() - start, 3),
    }
    metrics_path = Path(output_dir) / "run_metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2) + "\n")
    log.info("Run metrics: %s", json.dumps(metrics))
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="SSA baby names ETL pipeline")
    parser.add_argument("--source", type=Path, default=Path("data/sample"),
                        help="Directory of yobYYYY.txt files or names.zip")
    parser.add_argument("--output", type=Path, default=Path("output"),
                        help="Directory for the database, CSV files, and metrics")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    run(args.source, args.output)


if __name__ == "__main__":
    main()
