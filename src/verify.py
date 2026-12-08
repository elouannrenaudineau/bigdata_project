#!/usr/bin/env python3
"""Independent verification of the gold table.

Recomputes the home advantage by decade with the pure Python csv module
(no DuckDB, no SQL) from the raw file, and compares it with the Parquet
produced by the pipeline.

Usage: python src/verify.py            (S3 output, raw CSV in data/raw)
       python src/verify.py --local data
"""
import argparse
import csv
import datetime
import os
from collections import defaultdict

from pipeline import connect


def recompute(path):
    acc = defaultdict(lambda: [0, 0, 0, 0, 0])  # n, H, D, A, goal diff
    total = 0
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            total += 1
            if not row["date"] or row["home_score"] in ("", "NA") or row["away_score"] in ("", "NA"):
                continue
            hs, as_ = int(row["home_score"]), int(row["away_score"])
            decade = (int(row["date"][:4]) // 10) * 10
            venue = "neutral" if row["neutral"].strip().upper() == "TRUE" else "home"
            a = acc[(decade, venue)]
            a[0] += 1
            a[1] += hs > as_
            a[2] += hs == as_
            a[3] += hs < as_
            a[4] += hs - as_
    return total, acc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local")
    ap.add_argument("--raw-csv", default="data/raw/results.csv")
    args = ap.parse_args()
    print("namespace:", os.environ.get("KUBERNETES_NAMESPACE", "(local)"),
          "| date:", datetime.datetime.now().astimezone().isoformat(timespec="seconds"))

    total, acc = recompute(args.raw_csv)
    print(f"Independent count of data rows in results.csv: {total}")

    con, _, out = connect(args.local)
    rows = con.execute(
        f"SELECT decade, venue, matches, home_win_rate, draw_rate, away_win_rate, avg_goal_diff "
        f"FROM read_parquet('{out}/gold_home_advantage.parquet')"
    ).fetchall()

    ok = True
    for decade, venue, matches, hw, dr, aw, gd in rows:
        n, h, d, a, g = acc[(decade, venue)]
        exp = (n, round(h / n, 4), round(d / n, 4), round(a / n, 4), round(g / n, 3))
        got = (matches, hw, dr, aw, gd)
        same = exp[0] == got[0] and all(abs(x - y) < 1e-3 for x, y in zip(exp[1:], got[1:]))
        ok &= same
        print(f"{'OK ' if same else 'DIFF'} {decade} {venue:<8} gold={got} python={exp}")
    sum_gold = sum(r[2] for r in rows)
    print(f"Sum of matches in gold: {sum_gold} / rows in CSV: {total}")
    ok &= sum_gold == sum(v[0] for v in acc.values())
    print("VERIFICATION", "PASSED" if ok else "FAILED")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
