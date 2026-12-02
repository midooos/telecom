"""Vérifie la connexion Snowflake et les tables RAW."""

import os

import snowflake.connector

RAW_TABLES = (
    "RAW_PARC",
    "RAW_DATA",
    "RAW_REFILL",
    "RAW_TRAFIC",
    "RAW_ACTIVATION",
)


def main():
    """Compte les lignes RAW avant l'ajout du chargement COPY INTO."""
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
            for table in RAW_TABLES:
                # TODO : remplacer le comptage par COPY INTO selon le format Kafka vers S3.
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                result = cursor.fetchone()
                if result is None:
                    raise RuntimeError(f"Aucun résultat pour {table}")
                print(f"{table}: {result[0]} lignes")
        finally:
            cursor.close()
    finally:
        connection.close()


if __name__ == "__main__":
    main()
