"""Charge les cinq fichiers sources dans Postgres par lots."""

import logging
import os
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pandas as pd
import psycopg2
from dotenv import load_dotenv
from psycopg2 import sql
from psycopg2.extras import execute_values

ROOT = Path(__file__).resolve().parents[1]
CHUNK_SIZE = 50_000
TABLE_SPECS = (
    (
        "DATA_PARC_M05.txt",
        "data_parc",
        (
            "CONTRAT_CLIENT",
            "OFFRE_COMMERCIAL",
            "DESC_SEGMENT_CLIENT",
            "DATE_ACTIVATION",
            "STATUT",
        ),
        ("DATE_ACTIVATION",),
        (),
        (),
    ),
    (
        "DATA_DATA_M05.txt",
        "data_data",
        (
            "MOIS_YEAR",
            "CONTRAT_CLIENT",
            "OFFRE",
            "TYPE_TRAFIC",
            "TAXATION",
            "RESEAU_APPEL",
            "NBRE",
            "VOLUME",
            "COUT_TOTAL",
        ),
        ("MOIS_YEAR",),
        ("NBRE",),
        ("VOLUME", "COUT_TOTAL"),
    ),
    (
        "DATA_ACTIVATION_M05.txt",
        "data_activation",
        (
            "MOIS_YEAR",
            "CONTRAT_CLIENT",
            "OFFRE",
            "CODE_USSD_SERVICE",
            "USSD_SERVICE",
            "USSD_SERVICE_OPTION",
            "NBR_ACTIVATION",
            "COUT_TTC",
        ),
        ("MOIS_YEAR",),
        ("NBR_ACTIVATION",),
        ("COUT_TTC",),
    ),
    (
        "DATA_Refill_M05.txt",
        "data_refill",
        (
            "MOIS_YEAR",
            "CONTRAT_CLIENT",
            "OFFRE_COMMERCIAL",
            "TYPE_RECHARGE",
            "NBR_RECHARGE",
            "MONTANT_RECHARGE",
            "MONTANT_BONUS_RECHARGE",
        ),
        ("MOIS_YEAR",),
        ("NBR_RECHARGE",),
        ("MONTANT_RECHARGE", "MONTANT_BONUS_RECHARGE"),
    ),
    (
        "DATA_TRAFIC_M05.txt",
        "data_trafic",
        (
            "MOIS_YEAR",
            "CONTRAT_CLIENT",
            "OFFRE",
            "CODE_TYPE_TRAFIC",
            "TAXATION",
            "RESEAU_APPEL",
            "DES_DESTINATION_TRAFIC",
            "NBR_APPEL",
            "DUREE_APPEL",
            "COUT_TTC",
        ),
        ("MOIS_YEAR",),
        ("NBR_APPEL", "DUREE_APPEL"),
        ("COUT_TTC",),
    ),
)

LOGGER = logging.getLogger(__name__)


def parse_date_column(values, filename, column):
    """Convertit les dates source et signale les formats inattendus."""
    present = values != ""
    if column == "DATE_ACTIVATION":
        parsed = pd.Series(pd.NaT, index=values.index, dtype="datetime64[ns]")
        has_time = values.str.len() == 19
        date_only = values.str.len() == 10
        parsed.loc[has_time] = pd.to_datetime(
            values.loc[has_time],
            format="%d/%m/%Y %H:%M:%S",
            errors="coerce",
        )
        parsed.loc[date_only] = pd.to_datetime(
            values.loc[date_only],
            format="%d/%m/%Y",
            errors="coerce",
        )
    else:
        parsed = pd.to_datetime(
            values.where(present),
            format="%m/%Y",
            errors="coerce",
        )

    invalid = present & parsed.isna()
    if invalid.any():
        raise ValueError(
            f"{filename}: {column} contient {int(invalid.sum())} date(s) invalide(s)"
        )

    if column == "MOIS_YEAR":
        return parsed.map(lambda value: None if pd.isna(value) else value.date())
    return parsed.map(
        lambda value: None if pd.isna(value) else value.to_pydatetime()
    )


def parse_integer(value, filename, column):
    """Convertit un entier sans masquer les valeurs non valides."""
    if value == "":
        return None
    try:
        number = Decimal(value)
    except InvalidOperation as error:
        raise ValueError(f"{filename}: valeur invalide dans {column}") from error
    if not number.is_finite() or number != number.to_integral_value():
        raise ValueError(f"{filename}: valeur non entière dans {column}")
    return int(number)


def parse_decimal(value, filename, column):
    """Convertit un montant en conservant sa précision décimale."""
    if value == "":
        return None
    try:
        number = Decimal(value)
    except InvalidOperation as error:
        raise ValueError(f"{filename}: valeur invalide dans {column}") from error
    if not number.is_finite():
        raise ValueError(f"{filename}: valeur non finie dans {column}")
    return number


def prepare_chunk(chunk, filename, columns, date_columns, integer_columns, decimal_columns):
    """Convertit un lot selon le schéma Postgres."""
    for column in date_columns:
        chunk[column] = parse_date_column(chunk[column], filename, column)
    for column in integer_columns:
        chunk[column] = chunk[column].map(
            lambda value: parse_integer(value, filename, column)
        )
    for column in decimal_columns:
        chunk[column] = chunk[column].map(
            lambda value: parse_decimal(value, filename, column)
        )

    converted_columns = set(date_columns + integer_columns + decimal_columns)
    for column in set(columns) - converted_columns:
        chunk[column] = chunk[column].map(
            lambda value: None if pd.isna(value) or value == "" else value
        )
    return chunk


def to_postgres_rows(chunk):
    """Remplace les valeurs manquantes pandas par des NULL Python."""
    return [
        tuple(None if pd.isna(value) else value for value in row)
        for row in chunk.itertuples(index=False, name=None)
    ]


def load_table(cursor, spec):
    """Charge un fichier en lots et retourne le nombre de lignes."""
    filename, table, columns, dates, integers, decimals = spec
    path = ROOT / "data" / "raw" / filename
    loaded = 0
    statement = sql.SQL("INSERT INTO {} ({}) VALUES %s").format(
        sql.Identifier("public", table),
        sql.SQL(", ").join(sql.Identifier(column) for column in columns),
    )
    statement = statement.as_string(cursor)

    for chunk in pd.read_csv(
        path,
        sep="|",
        dtype="string",
        keep_default_na=False,
        chunksize=CHUNK_SIZE,
    ):
        if tuple(chunk.columns) != columns:
            raise ValueError(f"{filename}: en-tête différent du schéma attendu")
        prepare_chunk(chunk, filename, columns, dates, integers, decimals)
        rows = to_postgres_rows(chunk)
        execute_values(cursor, statement, rows, page_size=1_000)
        loaded += len(rows)

    return loaded


def get_connection_settings():
    """Lit la configuration Postgres depuis le fichier .env."""
    load_dotenv(ROOT / ".env")
    required = (
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "POSTGRES_DB",
        "SOURCE_DB_HOST",
    )
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise RuntimeError(f"Variables Postgres manquantes : {', '.join(missing)}")

    return {
        "host": os.environ["SOURCE_DB_HOST"],
        "port": int(os.getenv("SOURCE_DB_PORT", "5433")),
        "dbname": os.environ["POSTGRES_DB"],
        "user": os.environ["POSTGRES_USER"],
        "password": os.environ["POSTGRES_PASSWORD"],
    }


def main():
    """Remplace les données par un chargement transactionnel complet."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    connection = psycopg2.connect(**get_connection_settings())
    try:
        with connection:
            with connection.cursor() as cursor:
                tables = sql.SQL(", ").join(
                    sql.Identifier("public", spec[1]) for spec in TABLE_SPECS
                )
                cursor.execute(
                    sql.SQL("TRUNCATE TABLE {} RESTART IDENTITY").format(tables)
                )
                for spec in TABLE_SPECS:
                    row_count = load_table(cursor, spec)
                    LOGGER.info("%s : %s lignes chargées", spec[1], row_count)
    finally:
        connection.close()


if __name__ == "__main__":
    main()
