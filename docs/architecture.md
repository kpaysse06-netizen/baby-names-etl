# Architecture

```mermaid
flowchart LR
    subgraph Source["Data source"]
        SSA["SSA names.zip<br/>(yobYYYY.txt files)"]
        Sample["data/sample/<br/>bundled subset"]
    end

    subgraph Container["Docker container (python:3.12-slim)"]
        E["<b>Extract</b><br/>pipeline/extract.py<br/>read yob*.txt from dir or zip<br/>year parsed from filename"]
        T["<b>Transform</b><br/>pipeline/transform.py<br/>clean + validate rows<br/>merge duplicates<br/>rank & % of births per year/sex<br/>per-name summary"]
        L["<b>Load</b><br/>pipeline/load.py<br/>drop & recreate tables<br/>(idempotent)"]
        Tests["pytest<br/>tests/"]
    end

    subgraph Storage["Storage (mounted volume)"]
        DB[("output/baby_names.db<br/>SQLite<br/>• names_by_year<br/>• name_summary")]
    end

    SSA -.->|"scripts/make_sample.py"| Sample
    Sample --> E
    E --> T
    T --> L
    L --> DB
    Tests -.->|"verify"| E
    Tests -.->|"verify"| T
    Tests -.->|"verify"| L
```

## Components

| Stage | File | Input | Output |
|---|---|---|---|
| Extract | `pipeline/extract.py` | Directory of `yobYYYY.txt` files or `names.zip` | Raw records: `year`, `name`, `sex`, `count` (strings) |
| Transform | `pipeline/transform.py` | Raw records | Cleaned yearly records with `rank` and `pct_of_births`; one summary row per name/sex |
| Load | `pipeline/load.py` | Transformed records | SQLite tables `names_by_year` and `name_summary` |
| Orchestration | `pipeline/__main__.py` | CLI args `--source`, `--db` | Runs E → T → L and logs row counts |

## Output schema

**names_by_year**: one row per (year, name, sex)

| column | type | notes |
|---|---|---|
| year | INTEGER | |
| name | TEXT | capitalized |
| sex | TEXT | `F` or `M` |
| count | INTEGER | > 0 |
| rank | INTEGER | 1 = most popular in that year/sex; ties share a rank |
| pct_of_births | REAL | percent of that year/sex total in the dataset |

**name_summary**: one row per (name, sex): `total_count`, `first_year`, `last_year`, `peak_year`, `peak_count`, `years_present`.
