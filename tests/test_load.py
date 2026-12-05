import sqlite3

from pipeline.__main__ import run
from pipeline.load import load
from pipeline.transform import transform


def query(db, sql):
    with sqlite3.connect(db) as conn:
        return conn.execute(sql).fetchall()


def test_load_creates_tables_with_rows(messy_dir, tmp_path):
    from pipeline.extract import extract
    ranked, summary = transform(extract(messy_dir))
    db = tmp_path / "out" / "test.db"
    load(ranked, summary, db)

    assert query(db, "SELECT COUNT(*) FROM names_by_year")[0][0] == len(ranked)
    assert query(db, "SELECT COUNT(*) FROM name_summary")[0][0] == len(summary)


def test_pipeline_is_idempotent(sample_dir, tmp_path):
    db = tmp_path / "baby_names.db"
    first = run(sample_dir, db)
    run(sample_dir, db)
    count = query(db, "SELECT COUNT(*) FROM names_by_year")[0][0]
    assert count == first["ranked"]


def test_loaded_data_is_queryable(sample_dir, tmp_path):
    db = tmp_path / "baby_names.db"
    run(sample_dir, db)
    top = query(db, "SELECT name FROM names_by_year "
                    "WHERE rank = 1 ORDER BY year, sex")
    assert len(top) > 0
    bad = query(db, "SELECT COUNT(*) FROM names_by_year "
                    "WHERE sex NOT IN ('F','M') OR count <= 0")
    assert bad[0][0] == 0
