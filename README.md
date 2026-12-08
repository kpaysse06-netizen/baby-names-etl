# Baby Names ETL Pipeline

**Author:** Kendall Paysse (xmw2sb)

A containerized extract → transform → load pipeline for U.S. baby name data. It reads the
Social Security Administration's yearly name files, rejects invalid rows, ranks every name
within its year and sex, computes each name's share of births and an all-years summary,
and saves the result as a SQLite database plus CSV files in a folder mounted from the host.
Optionally, it also loads the results into MongoDB Atlas.

## Data source

**[Baby Names from Social Security Card Applications – National Data](https://catalog.data.gov/dataset/baby-names-from-social-security-card-applications-national-data)**,
published by the U.S. Social Security Administration on data.gov
(download: <https://www.ssa.gov/oact/babynames/limits.html>, "National data").

- Format: `names.zip` holds one file per year, `yob1880.txt` … `yobYYYY.txt`. Each line is
  `Name,Sex,Count` (CSV text, no header), e.g. `Olivia,F,15329`.
- Names with fewer than 5 births in a year are left out by SSA for privacy.
- License: public domain ([CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)).

**Sample data:** `data/sample/` contains the real SSA files for 2021–2023, cut to the top 50
names per sex per year (300 rows) with `scripts/make_sample.py`. No account or API key is needed.

## Architecture

![Architecture diagram: SSA files are copied into the container, extracted, transformed, and loaded into ./output on the host through a bind mount](assets/architecture.svg)

| Stage | Function | What it does |
|---|---|---|
| Extract | `pipeline/extract.py` → `extract()` | Reads every `yobYYYY.txt` from a folder or `names.zip`; takes the year from the file name; yields raw records (`year`, `name`, `sex`, `count` as text) one at a time, so the full dataset never sits in memory all at once |
| Transform | `pipeline/transform.py` → `transform()` | Rejects rows with an invalid name, sex, or count (each one is logged and counted); trims and capitalizes names; converts counts to integers; merges duplicate (year, name, sex) rows; ranks names per year and sex (ties share a rank); computes `pct_of_births`; builds a per-name summary |
| Load | `pipeline/load.py` → `load()` | Writes the SQLite tables `names_by_year` and `name_summary` plus a CSV copy of each; replaces them on every run (idempotent) |
| Load (optional) | `pipeline/load_mongodb.py` → `load_mongodb()` | If `MONGODB_ATLAS_URL` is set, also replaces the `names_by_year` and `name_summary` collections in MongoDB |
| Run | `pipeline/__main__.py` → `run()` | Runs the three stages in order and saves run metrics |

## Build, run, and test

Requirements: Docker only (Rancher Desktop or Docker Desktop). Run these from the repository root.

**1. Build the image**

```bash
docker build -t baby-names-etl .
```

**2. Run the complete pipeline on the sample data** (one command)

```bash
docker run --rm -v "$PWD/output":/app/output baby-names-etl
```

`-v "$PWD/output":/app/output` mounts the host folder `./output` into the container at
`/app/output` (as in Class 09, §2.4), so the results stay on your computer after the
container exits. Docker creates `./output` if it does not exist.

**3. Run all automated tests inside the container** (separate command)

```bash
docker run --rm baby-names-etl pytest -v
```

pytest prints `PASSED`/`FAILED` for each test and exits with a non-zero status if any test fails.

> Windows PowerShell: replace `"$PWD/output"` with `"${PWD}/output"`.

### Or run the published image without building

The image is published on the GitHub Container Registry with the version tag `0.1.0`, for both
Intel/AMD (`linux/amd64`) and Apple-chip (`linux/arm64`) computers. Docker downloads it on first use:

```bash
docker run --rm -v "$PWD/output":/app/output ghcr.io/kpaysse06-netizen/baby-names-etl:0.1.0
docker run --rm ghcr.io/kpaysse06-netizen/baby-names-etl:0.1.0 pytest -v
```

### Configuration

**None is required** for the sample run above: no accounts, API keys, or environment variables.

Command-line options:

| Argument | Default | Meaning |
|---|---|---|
| `--source` | `data/sample` | Folder of `yobYYYY.txt` files, or `names.zip` |
| `--output` | `output` | Folder for the results |
| `--skip-mongodb` | off | Skip MongoDB even if `MONGODB_ATLAS_URL` is set |

Optional environment variables, for loading into MongoDB as well (see [`.env.example`](.env.example)):

| Variable | Meaning |
|---|---|
| `MONGODB_ATLAS_URL` | Connection string, e.g. `mongodb+srv://cluster0.xxxxx.mongodb.net`. If unset, MongoDB is skipped |
| `MONGODB_ATLAS_USER`, `MONGODB_ATLAS_PWD` | Database user and password |
| `MONGODB_DATABASE` | Database name (default `baby_names`) |

To load into MongoDB, either export the variables in your terminal and pass them by name, so the
password never appears in the command:

```bash
docker run --rm -e MONGODB_ATLAS_URL -e MONGODB_ATLAS_USER -e MONGODB_ATLAS_PWD \
  -v "$PWD/output":/app/output baby-names-etl
```

or copy `.env.example` to `.env`, fill it in, and run with `--env-file .env`. `.env` is listed
in `.gitignore` and `.dockerignore`, so credentials never go into Git or the image.

To run on the full SSA dataset (1880 to the latest year, about 2.2 million rows), download
`names.zip` and mount it read-only. If your browser unzipped it into a `names` folder, mount
that folder instead (`-v "$HOME/Downloads/names":/data/names:ro` and `--source /data/names`).

```bash
docker run --rm \
  -v "$HOME/Downloads/names.zip":/data/names.zip:ro \
  -v "$PWD/output":/app/output \
  baby-names-etl python -m pipeline --source /data/names.zip --output output
```

The full run took about 4 minutes and about 1 GB of memory in Docker (Rancher Desktop, 2 GB VM).

## Output

| | Location |
|---|---|
| On the host (persists) | `./output/` |
| Inside the container | `/app/output/` |

| File | Contents |
|---|---|
| `baby_names.db` | SQLite database with tables `names_by_year` and `name_summary` |
| `names_by_year.csv` | One row per year, name, and sex: `year, name, sex, count, rank, pct_of_births` |
| `name_summary.csv` | One row per name and sex: `name, sex, total_count, first_year, last_year, peak_year, peak_count, years_present` |
| `run_metrics.json` | Records read, rejected, merged, and written, MongoDB documents written, plus elapsed time |

With MongoDB enabled, the same rows are also in the collections `baby_names.names_by_year`
(300 documents for the sample) and `baby_names.name_summary` (108).

`pct_of_births` is the percent of births among the names in the input for that year and sex
(in the sample, the top 50 names per sex).

### Expected result

Step 2 prints:

```
INFO Extracted 300 raw rows from data/sample
INFO Transformed into 300 yearly rows and 108 name summaries (0 rows rejected)
INFO Loaded into output/baby_names.db, output/names_by_year.csv, output/name_summary.csv
INFO MONGODB_ATLAS_URL not set: skipping the optional MongoDB load
INFO Run metrics: {"source": "data/sample", "records_read": 300, "records_rejected": 0, "duplicates_merged": 0, "records_written": 300, "summary_rows_written": 108, "mongodb_documents_written": null, "elapsed_seconds": 0.01}
```

(`elapsed_seconds` varies.) The complete expected CSV files are in
[`data/expected_output/`](data/expected_output/), and a test checks that a sample run
reproduces them exactly. Excerpt of `names_by_year.csv` (top 3 per sex in 2023):

| year | name | sex | count | rank | pct_of_births |
|---|---|---|---|---|---|
| 2023 | Olivia | F | 15329 | 1 | 4.5219 |
| 2023 | Emma | F | 13590 | 2 | 4.0089 |
| 2023 | Charlotte | F | 12638 | 3 | 3.7281 |
| 2023 | Liam | M | 20904 | 1 | 4.8787 |
| 2023 | Noah | M | 19116 | 2 | 4.4614 |
| 2023 | Oliver | M | 14792 | 3 | 3.4522 |

## Tests

The SSA data is already clean, so `tests/fixtures/messy/` is a small, fixed input with
known problems (a digit in a name, an invalid sex, non-numeric, zero, and missing counts,
a duplicate name with different spacing and case, and a non-data file). `tests/conftest.py`
lists what each row should do.

| Required case | File | What it checks |
|---|---|---|
| Extraction | `tests/test_1_extract.py` | The fixture gives exactly 11 records with fields `year, name, sex, count`; year comes from the file name; zip and folder give the same records; missing or empty sources raise clear errors |
| Transformation | `tests/test_2_transform.py` | Specific values: `" 42 "` → `42`; `"  emma "` merges into `Emma` (100 + 50 = 150); ranks and percents (300/100 → 75%/25%); ties share a rank; summary totals and peak year |
| Invalid or missing data | `tests/test_3_invalid_data.py` | Each kind of invalid row is rejected; the fixture rejects exactly 5 rows, and each rejection is logged |
| Loading | `tests/test_4_load.py` | The database and CSV files have the expected columns and values; loading twice does not duplicate rows |
| Complete pipeline | `tests/test_5_pipeline.py` | The fixture produces the exact expected rows and metrics (11 read, 5 rejected, 1 merged, 5 written); the sample run matches `data/expected_output/` |
| MongoDB (optional load) | `tests/test_6_mongodb.py` | Settings come from environment variables; the collections get exactly the transformed rows and old documents are replaced. Uses a fake client, so no database or credentials are needed |

GitHub Actions (`.github/workflows/tests.yml`) builds the image and runs the tests and the
pipeline on every push.

## Run without Docker (optional)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pipeline     # data/sample -> output/
pytest -v
```

The core pipeline uses only the Python standard library (`csv`, `sqlite3`, `zipfile`, …).
`requirements.txt` adds `pymongo`/`dnspython` for the optional MongoDB load and `pytest` for the tests.

## Project layout

```
├── Dockerfile
├── requirements.txt          # pymongo, dnspython (optional MongoDB load), pytest
├── .env.example              # optional MongoDB settings
├── pipeline/                 # extract.py, transform.py, load.py, load_mongodb.py, __main__.py
├── tests/                    # pytest suite + fixtures/messy/
├── data/sample/              # sample input (SSA format)
├── data/expected_output/     # expected CSV output for the sample
├── assets/architecture.svg   # architecture diagram
├── assets/evidence/          # logs from extra-credit runs
├── scripts/make_sample.py    # rebuilds data/sample from the full names.zip
├── LICENSE
└── output/                   # created by a run (git-ignored)
```

## Extra credit

| Option | Evidence |
|---|---|
| **Run metrics**: records read, rejected, and written, plus elapsed time | Logged on every run and saved to `output/run_metrics.json` (see [Expected result](#expected-result)) |
| **Published image**: GitHub Container Registry (Lab 09, Step 5), version tag `0.1.0`, runs without a build | [Run the published image](#or-run-the-published-image-without-building); [`assets/evidence/ghcr-image.txt`](assets/evidence/ghcr-image.txt) (registry manifest: amd64 + arm64) and [`assets/evidence/ghcr-run.txt`](assets/evidence/ghcr-run.txt) (pipeline and tests run from `ghcr.io` after deleting every local copy) |
| **Database load**: MongoDB Atlas (Class 05) in addition to the files, credentials from environment variables, `.env.example` | [`assets/evidence/mongodb-run.txt`](assets/evidence/mongodb-run.txt) (pipeline run in Docker loading 408 documents) and [`assets/evidence/mongodb-query.txt`](assets/evidence/mongodb-query.txt) (a separate query reading them back from Atlas) |

## Credits and license

- **Data:** U.S. Social Security Administration, *Baby Names from Social Security Card
  Applications – National Data*, via [data.gov](https://catalog.data.gov/dataset/baby-names-from-social-security-card-applications-national-data). Public domain (CC0 1.0).
- **Tools:** Python, SQLite, [pytest](https://pytest.org), [PyMongo](https://pymongo.readthedocs.io),
  MongoDB Atlas, Docker, and the official `python:3.12-slim` image.
- **Code:** Kendall Paysse, released under the [MIT License](LICENSE).
