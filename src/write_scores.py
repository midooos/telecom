"""Scoring churn local et écriture Snowflake optionnelle."""

import argparse
import os
import sys
from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHEMIN_TABLE = PROJECT_ROOT / "data" / "processed" / "table_apprentissage.csv"
CHEMIN_MODELE = PROJECT_ROOT / "models" / "best_churn_model.joblib"
CHEMIN_SCORES = PROJECT_ROOT / "data" / "processed" / "scores_churn.csv"
TABLE_SNOWFLAKE = "TELECOM_CHURN.BUSINESS.SCORES_CHURN"

# Seuils provisoires; le seuil élevé reprend le seuil du ticket 6.
SEUIL_RISQUE_MOYEN = 0.30
SEUIL_RISQUE_ELEVE = 0.72157
TAILLE_LOT_SNOWFLAKE = 1_000


class IdentifiantsSnowflakeManquants(RuntimeError):
    """Configuration Snowflake requise mais absente."""


def _segmenter_risque(probabilites: np.ndarray) -> np.ndarray:
    if not 0 <= SEUIL_RISQUE_MOYEN < SEUIL_RISQUE_ELEVE <= 1:
        raise ValueError("Les seuils de risque doivent respecter 0 <= moyen < élevé <= 1.")
    return np.select(
        [
            probabilites >= SEUIL_RISQUE_ELEVE,
            probabilites >= SEUIL_RISQUE_MOYEN,
        ],
        ["élevé", "moyen"],
        default="faible",
    )


def calculer_scores(
    chemin_table: str | Path = CHEMIN_TABLE,
    chemin_modele: str | Path = CHEMIN_MODELE,
    date_calcul: date | None = None,
) -> pd.DataFrame:
    """Calcule une probabilité de churn pour chaque contrat de la table."""
    chemin_table = Path(chemin_table)
    chemin_modele = Path(chemin_modele)
    if not chemin_table.is_file():
        raise FileNotFoundError(f"Table d'entrée absente : {chemin_table}")
    if not chemin_modele.is_file():
        raise FileNotFoundError(f"Modèle sauvegardé absent : {chemin_modele}")

    table = pd.read_csv(chemin_table, dtype={"CONTRAT_CLIENT": "string"})
    if "CONTRAT_CLIENT" not in table:
        raise ValueError("La table d'entrée doit contenir CONTRAT_CLIENT.")
    if table.empty:
        raise ValueError("La table d'entrée ne contient aucun contrat.")
    if table["CONTRAT_CLIENT"].eq("").any():
        raise ValueError("La table d'entrée contient un identifiant contrat vide.")
    if table["CONTRAT_CLIENT"].duplicated().any():
        raise ValueError("La table d'entrée doit contenir une seule ligne par contrat.")

    modele = joblib.load(chemin_modele)
    if not hasattr(modele, "feature_names_in_"):
        raise ValueError("Le pipeline sauvegardé ne déclare pas les prédicteurs attendus.")
    colonnes_modele = list(modele.feature_names_in_)
    manquantes = sorted(set(colonnes_modele) - set(table.columns))
    if manquantes:
        raise ValueError(f"Prédicteurs requis absents de la table : {manquantes}")
    if "STATUT" in colonnes_modele or "CHURN" in colonnes_modele:
        raise ValueError("Le pipeline contient une variable cible ou un statut interdit.")
    mois_cible = [
        colonne
        for colonne in colonnes_modele
        if any(mois in colonne for mois in ("AVR", "MAI", "04/2026", "05/2026"))
    ]
    if mois_cible:
        raise ValueError(f"Le pipeline contient des variables de la période cible : {mois_cible}")

    if not hasattr(modele, "predict_proba"):
        raise ValueError("Le pipeline doit fournir predict_proba pour calculer PROBA_CHURN.")
    probabilites_classes = modele.predict_proba(table.loc[:, colonnes_modele])
    classes = list(modele.classes_)
    if 1 not in classes:
        raise ValueError("La classe churn (1) est absente du modèle sauvegardé.")
    probabilites = probabilites_classes[:, classes.index(1)]
    if not np.isfinite(probabilites).all() or ((probabilites < 0) | (probabilites > 1)).any():
        raise ValueError("Le modèle a produit une probabilité hors de l'intervalle [0, 1].")

    date_scores = (date_calcul or date.today()).isoformat()
    return pd.DataFrame(
        {
            "CONTRAT_CLIENT": table["CONTRAT_CLIENT"].astype(str),
            "PROBA_CHURN": probabilites,
            "SEGMENT_RISQUE": _segmenter_risque(probabilites),
            "DATE_CALCUL": date_scores,
        },
        columns=["CONTRAT_CLIENT", "PROBA_CHURN", "SEGMENT_RISQUE", "DATE_CALCUL"],
    )


def enregistrer_csv(
    scores: pd.DataFrame,
    chemin_sortie: str | Path = CHEMIN_SCORES,
) -> Path:
    """Écrit toujours les scores au format CSV."""
    colonnes_attendues = [
        "CONTRAT_CLIENT",
        "PROBA_CHURN",
        "SEGMENT_RISQUE",
        "DATE_CALCUL",
    ]
    if list(scores.columns) != colonnes_attendues:
        raise ValueError(f"Le CSV doit contenir les colonnes {colonnes_attendues}.")
    chemin_sortie = Path(chemin_sortie)
    chemin_sortie.parent.mkdir(parents=True, exist_ok=True)
    scores.to_csv(chemin_sortie, index=False)
    return chemin_sortie


def _parametres_snowflake(environ: dict[str, str]) -> dict[str, str]:
    obligatoires = [
        "SNOWFLAKE_ACCOUNT",
        "SNOWFLAKE_USER",
        "SNOWFLAKE_PASSWORD",
        "SNOWFLAKE_WAREHOUSE",
        "SNOWFLAKE_DATABASE",
    ]
    manquants = [nom for nom in obligatoires if not environ.get(nom, "").strip()]
    if manquants:
        raise IdentifiantsSnowflakeManquants(
            "variables d'environnement manquantes : " + ", ".join(manquants)
        )
    if environ["SNOWFLAKE_DATABASE"].strip().upper() != "TELECOM_CHURN":
        raise ValueError(
            "SNOWFLAKE_DATABASE doit valoir TELECOM_CHURN pour la table cible fixe."
        )

    parametres = {
        "account": environ["SNOWFLAKE_ACCOUNT"].strip(),
        "user": environ["SNOWFLAKE_USER"].strip(),
        "password": environ["SNOWFLAKE_PASSWORD"],
        "warehouse": environ["SNOWFLAKE_WAREHOUSE"].strip(),
        "database": environ["SNOWFLAKE_DATABASE"].strip(),
        "schema": "BUSINESS",
        "paramstyle": "qmark",
    }
    role = environ.get("SNOWFLAKE_ROLE", "").strip()
    if role:
        parametres["role"] = role
    return parametres


def ecrire_snowflake(
    scores: pd.DataFrame,
    environ: dict[str, str] | None = None,
) -> int:
    """Insère les scores dans la table Business en lots."""
    if environ is None:
        try:
            from dotenv import load_dotenv
        except ImportError as exc:
            raise RuntimeError(
                "python-dotenv est indisponible; vérifiez requirements.txt."
            ) from exc
        load_dotenv(PROJECT_ROOT / ".env", override=False)
        environ = os.environ
    parametres = _parametres_snowflake(environ)
    try:
        import snowflake.connector
    except ImportError as exc:
        raise RuntimeError(
            "Le connecteur Snowflake est indisponible; vérifiez requirements.txt."
        ) from exc

    requete = (
        f"INSERT INTO {TABLE_SNOWFLAKE} "
        "(CONTRAT_CLIENT, PROBA_CHURN, SEGMENT_RISQUE, DATE_CALCUL) "
        "VALUES (?, ?, ?, ?)"
    )
    lignes = [
        (
            str(contrat),
            float(probabilite),
            str(segment),
            date.fromisoformat(date_scores),
        )
        for contrat, probabilite, segment, date_scores in scores.itertuples(
            index=False, name=None
        )
    ]

    connexion = snowflake.connector.connect(**parametres, autocommit=False)
    try:
        curseur = connexion.cursor()
        try:
            for debut in range(0, len(lignes), TAILLE_LOT_SNOWFLAKE):
                curseur.executemany(
                    requete,
                    lignes[debut : debut + TAILLE_LOT_SNOWFLAKE],
                )
            connexion.commit()
        except Exception:
            connexion.rollback()
            raise
        finally:
            curseur.close()
    finally:
        connexion.close()
    return len(lignes)


def main(argv: list[str] | None = None) -> int:
    parseur = argparse.ArgumentParser(description=__doc__)
    parseur.add_argument(
        "--snowflake",
        action="store_true",
        help="Insérer les scores dans TELECOM_CHURN.BUSINESS.SCORES_CHURN.",
    )
    arguments = parseur.parse_args(argv)

    scores = calculer_scores()
    chemin_csv = enregistrer_csv(scores)
    print(f"CSV créé : {chemin_csv} ({len(scores):,} contrats)")
    print("Répartition des risques :")
    print(scores["SEGMENT_RISQUE"].value_counts().reindex(
        ["faible", "moyen", "élevé"], fill_value=0
    ).to_string())

    if arguments.snowflake:
        try:
            nombre = ecrire_snowflake(scores)
        except IdentifiantsSnowflakeManquants as exc:
            print(f"Écriture Snowflake annulée : {exc}", file=sys.stderr)
            return 2
        print(f"{nombre:,} scores insérés dans {TABLE_SNOWFLAKE}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
