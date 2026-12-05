"""Extract: read raw SSA yobYYYY.txt files from a directory or from names.zip.

Each SSA file is named yobYYYY.txt and has no header. Every line is:
    Name,Sex,Count
e.g. "Olivia,F,17728". The year comes from the file name.
"""

import csv
import io
import re
import zipfile
from collections.abc import Iterator
from pathlib import Path

YOB_PATTERN = re.compile(r"yob(\d{4})\.txt$")


def _read_lines(year: int, lines) -> Iterator[dict]:
    for row in csv.reader(lines):
        if not row:
            continue
        # Pad short rows so malformed lines reach the transform step,
        # which decides what is valid.
        name, sex, count = (row + ["", "", ""])[:3]
        yield {"year": year, "name": name, "sex": sex, "count": count}


def _iter_source(source: Path) -> Iterator[dict]:
    found = False
    if source.is_dir():
        for path in sorted(source.glob("yob*.txt")):
            match = YOB_PATTERN.search(path.name)
            if match:
                with path.open(newline="", encoding="utf-8") as f:
                    for record in _read_lines(int(match.group(1)), f):
                        found = True
                        yield record
    else:
        with zipfile.ZipFile(source) as zf:
            for member in sorted(zf.namelist()):
                match = YOB_PATTERN.search(member)
                if match:
                    with zf.open(member) as f:
                        text = io.TextIOWrapper(f, encoding="utf-8", newline="")
                        for record in _read_lines(int(match.group(1)), text):
                            found = True
                            yield record
    if not found:
        raise ValueError(f"No yobYYYY.txt data found in {source}")


def extract(source: Path) -> Iterator[dict]:
    """Return raw records (all values as text except year) from `source`.

    `source` can be a directory containing yobYYYY.txt files or the
    names.zip archive downloaded from ssa.gov.

    Records are yielded one at a time (a generator) rather than returned as a
    list, so the full 2-million-row dataset never has to sit in memory at once.
    Use list(extract(...)) to get them all. A missing or unsupported source
    raises immediately; a source with no yobYYYY.txt data raises ValueError
    once it has been read.
    """
    source = Path(source)
    if not source.exists():
        raise FileNotFoundError(f"Source not found: {source}")
    if not source.is_dir() and not zipfile.is_zipfile(source):
        raise ValueError(f"Source must be a directory or a .zip file: {source}")
    return _iter_source(source)
