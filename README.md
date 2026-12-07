# Home advantage in international football (DuckDB on Onyxia S3)

## Authors
- LASTNAME1, Firstname1
- LASTNAME2, Firstname2 (Group: GrXX)

## Prerequisites
Onyxia `vscode-pyspark` service (Python 3, `aws` CLI, S3 credentials in env vars `AWS_*`), internet access to GitHub, `pip install -r requirements.txt` (duckdb, pandas).

## Dataset
- **Name**: International football results from 1872 to 2026 (`results.csv`, `shootouts.csv`, `former_names.csv`) by Mart Jurisoo
- **URL**: https://github.com/martj42/international_results
- **License**: CC0 1.0 (check the repository page before submitting)
- **Download date**: DD December 2026 (fill in with the output of `download_data.sh`)
- **Size**: 3.8 MB (3,809,261 bytes, ~50,000 matches). `goalscorers.csv` is excluded on purpose (it would bring the total to 7.2 MB, above the 5 MB limit).

## Problem statement
Has the home advantage in international football changed over time? We compare, per decade, the home-win rate, draw rate and goal difference of matches played at home versus on neutral ground. The result is cross-checked by an independent pure-Python recomputation.

## S3 paths
- Raw: `s3://<BUCKET>/football/raw/` (`results.csv`, `shootouts.csv`, `former_names.csv`)
- Processed: `s3://<BUCKET>/football/processed/` (`silver_matches.parquet`, `gold_home_advantage.parquet`, `dq_report.parquet`)

`<BUCKET>` is the Onyxia namespace, e.g. `user-a-lovisi-ece`.

## Reproduction
```bash
git clone <URL-OF-THIS-REPO> && cd bigdata_project
pip install -r requirements.txt
export LAB_BUCKET_NAME="$KUBERNETES_NAMESPACE"

bash src/download_data.sh          # 1. download raw data to data/raw
bash src/upload_raw.sh             # 2. upload raw data to S3
python src/pipeline.py             # 3. bronze -> silver -> gold, writes Parquet to S3
python src/verify.py               # 4. independent check (pure Python) -> VERIFICATION PASSED
python src/bench.py                # 5. engine comparison (DuckDB / pandas / pure Python)
```
Restart: every step overwrites its outputs, so any step can simply be re-run. If S3 returns `InvalidAccessKeyId` or `ExpiredToken`, the temporary credentials expired: restart the Onyxia service, then re-run from step 2. Offline test without S3: `python src/pipeline.py --local data && python src/verify.py --local data`.
