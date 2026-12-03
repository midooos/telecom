"""Tests du chargement des fichiers sources dans Postgres."""

import pandas as pd

from ingestion import load_files_to_postgres


def test_to_postgres_rows_converts_pandas_missing_values_to_none():
    chunk = pd.DataFrame(
        {
            "TEXT": pd.Series(["", "value"], dtype="string"),
            "COUNT": pd.Series([pd.NA, 0], dtype="Int64"),
        }
    )

    prepared = load_files_to_postgres.prepare_chunk(
        chunk, "fixture.txt", ("TEXT",), (), (), ()
    )

    assert load_files_to_postgres.to_postgres_rows(prepared) == [
        (None, None),
        ("value", 0),
    ]
