"""Simule des événements CDC sur des contrats synthétiques."""

import argparse
import logging
import os
import re
import uuid

import psycopg2
from dotenv import load_dotenv
from load_files_to_postgres import ROOT

LOGGER = logging.getLogger(__name__)
RUN_ID_PATTERN = re.compile(r"[A-Za-z0-9-]{1,64}\Z")


def connection_settings():
    """Lit les paramètres Postgres depuis le fichier .env."""
    load_dotenv(ROOT / ".env")
    required = ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB", "SOURCE_DB_HOST")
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


def validate_run_id(run_id):
    """Refuse les identifiants de simulation hors du format attendu."""
    if not RUN_ID_PATTERN.fullmatch(run_id):
        raise ValueError("RUN_ID doit contenir 1 à 64 lettres, chiffres ou tirets")


def simulate(cursor, run_id):
    """Crée, suspend et supprime des clients de démonstration."""
    prefix = f"SIMULATION-{run_id}-"
    cursor.execute(
        'SELECT COUNT(*) FROM public.data_parc WHERE "CONTRAT_CLIENT" LIKE %s',
        (f"{prefix}%",),
    )
    existing = cursor.fetchone()[0]
    if existing:
        raise RuntimeError(
            f"La simulation {run_id} existe déjà; choisissez un autre RUN_ID "
            "ou nettoyez les lignes avec --cleanup."
        )

    created_id = f"{prefix}CREATE"
    suspended_id = f"{prefix}SUSPEND"
    deleted_id = f"{prefix}DELETE"
    for contract_id in (created_id, suspended_id, deleted_id):
        cursor.execute(
            """
            INSERT INTO public.data_parc
                ("CONTRAT_CLIENT", "OFFRE_COMMERCIAL", "DESC_SEGMENT_CLIENT",
                 "DATE_ACTIVATION", "STATUT")
            VALUES (%s, %s, %s, CURRENT_TIMESTAMP, 'A')
            """,
            (contract_id, "SIMULATION", "TEST CDC"),
        )

    cursor.execute(
        """
        UPDATE public.data_parc
        SET "STATUT" = 'S'
        WHERE "CONTRAT_CLIENT" = %s
        """,
        (suspended_id,),
    )
    if cursor.rowcount != 1:
        raise RuntimeError("La mise à jour du contrat de démonstration a échoué")

    cursor.execute(
        'DELETE FROM public.data_parc WHERE "CONTRAT_CLIENT" = %s',
        (deleted_id,),
    )
    if cursor.rowcount != 1:
        raise RuntimeError("La suppression du contrat de démonstration a échoué")

    return created_id, suspended_id, deleted_id


def cleanup(cursor, run_id):
    """Supprime les lignes synthétiques restantes après vérification S3."""
    prefix = f"SIMULATION-{run_id}-"
    cursor.execute(
        'DELETE FROM public.data_parc WHERE "CONTRAT_CLIENT" LIKE %s',
        (f"{prefix}%",),
    )
    return cursor.rowcount


def main(argv=None):
    """Exécute une simulation ou nettoie un RUN_ID déjà vérifié."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run-id",
        help="identifiant reproductible; généré automatiquement si absent",
    )
    parser.add_argument(
        "--cleanup",
        metavar="RUN_ID",
        help="supprime les contrats synthétiques après validation des fichiers S3",
    )
    args = parser.parse_args(argv)
    run_id = args.cleanup or args.run_id or uuid.uuid4().hex
    validate_run_id(run_id)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    connection = psycopg2.connect(**connection_settings())
    try:
        with connection:
            with connection.cursor() as cursor:
                if args.cleanup:
                    deleted = cleanup(cursor, run_id)
                    LOGGER.info("%s lignes synthétiques supprimées pour %s", deleted, run_id)
                else:
                    ids = simulate(cursor, run_id)
                    LOGGER.info("Simulation %s terminée et validée", run_id)
                    LOGGER.info("Création : %s", ids[0])
                    LOGGER.info("Suspension : %s", ids[1])
                    LOGGER.info("Suppression : %s", ids[2])
                    LOGGER.info(
                        "Après vérification des événements S3, nettoyer avec "
                        "--cleanup %s",
                        run_id,
                    )
    finally:
        connection.close()


if __name__ == "__main__":
    main()
