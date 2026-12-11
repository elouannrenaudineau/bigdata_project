#!/usr/bin/env python3
"""Measure the same aggregation with 3 engines (justifies the technical choice).
Usage: python src/bench.py [data/raw/results.csv]
"""
import csv
import datetime
import os
import statistics
import sys
import time
from collections import defaultdict

import duckdb

PATH = sys.argv[1] if len(sys.argv) > 1 else "data/raw/results.csv"
RUNS = 5


def with_duckdb():
    return duckdb.sql(f"""
        SELECT (year(date)//10)*10 AS decade, neutral, count(*) n,
               avg((home_score>away_score)::INT) hw
        FROM read_csv('{PATH}', header=true, nullstr='NA')
        WHERE home_score IS NOT NULL AND away_score IS NOT NULL
        GROUP BY 1, 2""").fetchall()


def with_pandas():
    import pandas as pd
    df = pd.read_csv(PATH).dropna(subset=["home_score", "away_score"])
    df["decade"] = (pd.to_datetime(df["date"]).dt.year // 10) * 10
    df["hw"] = (df["home_score"] > df["away_score"]).astype(int)
    return df.groupby(["decade", "neutral"]).agg(n=("hw", "size"), hw=("hw", "mean"))


def with_python():
    acc = defaultdict(lambda: [0, 0])
    with open(PATH, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["home_score"] in ("", "NA") or r["away_score"] in ("", "NA"):
                continue
            a = acc[((int(r["date"][:4]) // 10) * 10, r["neutral"])]
            a[0] += 1
            a[1] += int(r["home_score"]) > int(r["away_score"])
    return acc


def timeit(fn):
    times = []
    for _ in range(RUNS):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return statistics.median(times), min(times)


if __name__ == "__main__":
    print("namespace:", os.environ.get("KUBERNETES_NAMESPACE", "(local)"),
          "| date:", datetime.datetime.now().astimezone().isoformat(timespec="seconds"))
    print(f"{'engine':<12}{'median (s)':>12}{'best (s)':>12}   ({RUNS} runs, {PATH})")
    for name, fn in (("duckdb", with_duckdb), ("pandas", with_pandas), ("pure python", with_python)):
        try:
            med, best = timeit(fn)
            print(f"{name:<12}{med:>12.3f}{best:>12.3f}")
        except ImportError:
            print(f"{name:<12}  not installed, skipped")
