#!/usr/bin/env python3
"""Bronze -> silver -> gold pipeline with DuckDB.

S3 mode (Onyxia):  python src/pipeline.py
Local mode (test): python src/pipeline.py --local data
"""
import argparse
import datetime
import os
import pathlib
import time

import duckdb

SQL_DIR = pathlib.Path(__file__).parent / "sql"


def connect(local=None):
    """Return (connection, RAW path, OUT path)."""
    con = duckdb.connect()
    if local:
        raw, out = f"{local}/raw", f"{local}/processed"
        pathlib.Path(out).mkdir(parents=True, exist_ok=True)
        return con, raw, out
    bucket = os.environ.get("LAB_BUCKET_NAME") or os.environ["KUBERNETES_NAMESPACE"]
    endpoint = os.environ["AWS_S3_ENDPOINT"].replace("https://", "").replace("http://", "")
    con.sql("INSTALL httpfs; LOAD httpfs;")
    token = os.environ.get("AWS_SESSION_TOKEN")
    token_part = f", SESSION_TOKEN '{token}'" if token else ""
    con.sql(
        f"CREATE OR REPLACE SECRET onyxia (TYPE S3, KEY_ID '{os.environ['AWS_ACCESS_KEY_ID']}', "
        f"SECRET '{os.environ['AWS_SECRET_ACCESS_KEY']}'{token_part}, "
        f"ENDPOINT '{endpoint}', URL_STYLE 'path', USE_SSL true)"
    )
    return con, f"s3://{bucket}/football/raw", f"s3://{bucket}/football/processed"


def run_sql_file(con, name, raw, out):
    sql = (SQL_DIR / name).read_text().replace("{RAW}", raw).replace("{OUT}", out)
    t0 = time.perf_counter()
    con.execute(sql)
    print(f"  {name}: {time.perf_counter() - t0:.2f}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", help="local base directory instead of S3 (tests)")
    args = ap.parse_args()

    # Execution trace header: identifier + date/time (required on screenshots)
    print("=" * 60)
    print("namespace :", os.environ.get("KUBERNETES_NAMESPACE", "(local)"))
    print("started   :", datetime.datetime.now().astimezone().isoformat(timespec="seconds"))
    print("duckdb    :", duckdb.__version__)

    con, raw, out = connect(args.local)
    print("raw       :", raw)
    print("processed :", out)
    print("=" * 60)

    t0 = time.perf_counter()
    run_sql_file(con, "01_silver.sql", raw, out)
    run_sql_file(con, "02_gold.sql", raw, out)

    for table in ("silver_matches", "gold_home_advantage", "dq_report"):
        con.execute(f"COPY {table} TO '{out}/{table}.parquet' (FORMAT parquet)")
        n = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        print(f"  wrote {out}/{table}.parquet ({n} rows)")

    print("\nDATA QUALITY REPORT")
    for issue, rows, treatment in con.execute("SELECT * FROM dq_report").fetchall():
        print(f"  {rows:>6}  {issue}  ->  {treatment}")

    print("\nGOLD (since 1950)")
    print(con.execute(
        "SELECT * FROM gold_home_advantage WHERE decade >= 1950"
    ).fetchdf().to_string(index=False))

    print(f"\nTotal pipeline time: {time.perf_counter() - t0:.2f}s")
    print("finished  :", datetime.datetime.now().astimezone().isoformat(timespec="seconds"))


if __name__ == "__main__":
    main()
