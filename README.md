# Baby Names ETL Pipeline

**Author:** kpaysse06 (xmw2sb)

An extract → transform → load pipeline for the U.S. Social Security Administration's
**[Baby Names from Social Security Card Applications – National Data](https://catalog.data.gov/dataset/baby-names-from-social-security-card-applications-national-data)**
(listed on data.gov). It reads the raw yearly files, cleans and ranks them, and loads
the result into a SQLite database. Everything runs in Docker.

See [docs/architecture.md](docs/architecture.md) for the architecture diagram.

## Dataset

SSA publishes one file per year (`yob1880.txt` … `yobYYYY.txt`) inside `names.zip`.
Each line is `Name,Sex,Count` with no header, e.g. `Olivia,F,17728`. Names with fewer
than 5 occurrences in a year are excluded by SSA for privacy. The data is published by
the Social Security Administration under a public domain license
([CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)), so it can be
redistributed here.

`data/sample/` holds a small subset in the same format so the pipeline runs out of the box.

## Quick start (Docker)

```bash
docker build -t baby-names-etl .

# Run the pipeline on the sample data; the database lands in ./output/
docker run --rm -v "$(pwd)/output:/app/output" baby-names-etl

# Run the automated tests
docker run --rm baby-names-etl pytest -v
```

Query the result:

```bash
sqlite3 output/baby_names.db \
  "SELECT year, sex, name, count FROM names_by_year WHERE rank = 1 ORDER BY year, sex;"
```

### Run on the full dataset

Download `names.zip` from <https://www.ssa.gov/oact/babynames/limits.html>
("National data") and mount it into the container:

```bash
docker run --rm \
  -v "$HOME/Downloads/names.zip:/data/names.zip:ro" \
  -v "$(pwd)/output:/app/output" \
  baby-names-etl python -m pipeline --source /data/names.zip --db output/baby_names.db
```

## Run without Docker

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pipeline            # uses data/sample → output/baby_names.db
pytest -v
```

## Pipeline steps

1. **Extract** (`pipeline/extract.py`): reads every `yobYYYY.txt` from a directory or
   straight out of `names.zip` and takes the year from the file name.
2. **Transform** (`pipeline/transform.py`):
   - trims and capitalizes names; drops rows with non-letter names, sex other than F/M,
     or a missing/non-positive count
   - merges duplicate (year, name, sex) rows
   - ranks names within each year and sex (ties share a rank) and computes percent of births
   - builds a per-name summary (total, first/last year, peak year)
3. **Load** (`pipeline/load.py`): writes `names_by_year` and `name_summary` to SQLite.
   Tables are recreated each run, so re-running is safe (idempotent).

## Tests

`tests/` covers each stage plus the full run: parsing directories and zips, rejecting bad
rows, merging duplicates, ranking with ties, percentages summing to 100, summary
statistics, schema constraints, and idempotent reloads. GitHub Actions
(`.github/workflows/tests.yml`) builds the image and runs the tests on every push.

## Project layout

```
├── Dockerfile
├── pipeline/            # extract.py, transform.py, load.py, __main__.py
├── tests/               # pytest suite
├── data/sample/         # sample yobYYYY.txt files
├── scripts/make_sample.py  # rebuild data/sample from the real names.zip
├── docs/architecture.md # architecture diagram
└── output/              # generated SQLite DB (git-ignored)
```
