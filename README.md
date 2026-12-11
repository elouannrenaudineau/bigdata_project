# Big Data Project

## Authors
RENAUDINEAU Elouann, LOVISI Alexandre

## Prerequisites
Compte Onyxia, service VSCode-python (PySpark), Python 3.x, packages : duckdb, pandas (voir requirements.txt), AWS CLI

## Dataset
- Nom : International football results (martj42)
- URL : https://github.com/martj42/international_results
- Licence : <à compléter>
- Date de téléchargement : 9 décembre 2026
- Taille : ≈ 3,8 Mo (3 809 261 octets)

## Problem statement
Les équipes jouant à domicile gagnent-elles plus souvent, et cet avantage a-t-il évolué par décennie ? Nous mesurons le taux de victoire domicile/extérieur à partir de 50 093 matchs internationaux. Le résultat est recalculé indépendamment pour vérification.

## S3 paths
- Raw : s3://user-a-lovisi-ece/football/raw/
- Processed : s3://user-a-lovisi-ece/football/processed/

## Reproduction
1. `git clone https://github.com/elouannrenaudineau/bigdata_project.git && cd bigdata_project`
2. `pip install -r requirements.txt`
3. `bash src/download_data.sh`
4. `bash src/upload_raw.sh`
5. `python src/pipeline.py`
6. `python src/verify.py`
7. `python src/bench.py`

Si `InvalidAccessKeyId` : les clés S3 ont expiré (~12 h). Recoller le bloc de connexion d'Onyxia, refaire les `export AWS_...`, puis relancer à partir de l'étape 4. Les scripts sont idempotents.