"""Charge les fichiers JSON Debezium des cinq tables RAW dans Snowflake."""

import os
import re
from pathlib import Path

import snowflake.connector

COPY_STATEMENTS = re.compile(
    r"(?im)^\s*COPY\s+INTO\b.*?;\s*",
    re.DOTALL,
)
SQL_FILE = Path("/opt/airflow/snowflake/03_raw_tables.sql")


def load_copy_statements():
    """Extrait les COPY INTO du script RAW sans exécuter son DDL."""
    if not SQL_FILE.is_file():
        raise FileNotFoundError(f"Script RAW introuvable : {SQL_FILE}")
    script = SQL_FILE.read_text(encoding="utf-8")
    statements = [match.strip().rstrip(";") for match in COPY_STATEMENTS.findall(script)]
    if len(statements) != 5:
        raise RuntimeError(
            f"Cinq instructions COPY INTO attendues dans {SQL_FILE}, trouvées : "
            f"{len(statements)}"
        )
    return statements


def main():
    """Exécute le chargement COPY INTO des cinq tables RAW."""
    required_variables = (
        "SNOWFLAKE_ACCOUNT",
        "SNOWFLAKE_USER",
        "SNOWFLAKE_PASSWORD",
        "SNOWFLAKE_WAREHOUSE",
        "SNOWFLAKE_DATABASE",
    )
    missing_variables = [name for name in required_variables if not os.getenv(name)]
    if missing_variables:
        raise RuntimeError(
            f"Variables Snowflake manquantes : {', '.join(missing_variables)}"
        )

    connection = snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database=os.environ["SNOWFLAKE_DATABASE"],
        schema="RAW",
        role=os.getenv("SNOWFLAKE_ROLE", "TRANSFORMER"),
    )
    try:
        cursor = connection.cursor()
        try:
            for statement in load_copy_statements():
                cursor.execute(statement)
                result = cursor.fetchall()
                print(f"COPY terminé : {result}")
        finally:
            cursor.close()
    finally:
        connection.close()


if __name__ == "__main__":
    main()
