"""Build data/sample/ from the real SSA names.zip.

Download names.zip in your browser from
https://www.ssa.gov/oact/babynames/limits.html ("National data"), then run:

    python scripts/make_sample.py ~/Downloads/names.zip --years 2021 2022 2023 --top 50

The source can also be the unzipped folder (macOS often unzips downloads
automatically), e.g. ~/Downloads/names.

This keeps the top N names per sex for each chosen year, in the original
yobYYYY.txt format, so the repo stays small.
"""

import argparse
import zipfile
from collections import defaultdict
from pathlib import Path


def read_year(source: Path, year: int) -> str:
    if source.is_dir():
        return (source / f"yob{year}.txt").read_text(encoding="utf-8")
    with zipfile.ZipFile(source) as zf:
        return zf.read(f"yob{year}.txt").decode("utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", type=Path, help="names.zip or the unzipped folder")
    parser.add_argument("--years", type=int, nargs="+", default=[2021, 2022, 2023])
    parser.add_argument("--top", type=int, default=50)
    parser.add_argument("--out", type=Path, default=Path("data/sample"))
    args = parser.parse_args()

    # Read everything first so a bad source path doesn't wipe the existing sample.
    samples = {}
    for year in args.years:
        by_sex = defaultdict(list)
        for line in read_year(args.source, year).splitlines():
            name, sex, count = line.split(",")
            by_sex[sex].append((name, sex, int(count)))
        keep = []
        for sex in sorted(by_sex):
            keep += sorted(by_sex[sex], key=lambda r: -r[2])[: args.top]
        samples[year] = keep

    args.out.mkdir(parents=True, exist_ok=True)
    for old in args.out.glob("yob*.txt"):
        old.unlink()
    for year, keep in samples.items():
        out = args.out / f"yob{year}.txt"
        out.write_text("".join(f"{n},{s},{c}\n" for n, s, c in keep))
        print(f"wrote {out} ({len(keep)} rows)")


if __name__ == "__main__":
    main()
