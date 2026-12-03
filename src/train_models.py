"""Comparaison des modèles churn avec validation croisée stratifiée."""

from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, make_scorer, precision_score, recall_score
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHEMIN_TABLE = PROJECT_ROOT / "data" / "processed" / "table_apprentissage.csv"
CHEMIN_MODELE = PROJECT_ROOT / "models" / "best_churn_model.joblib"
GRAINE_ALEATOIRE = 42
N_FOLDS = 5


def _charger_donnees(chemin: str | Path) -> tuple[pd.DataFrame, pd.Series]:
    chemin = Path(chemin)
    if not chemin.is_file():
        raise FileNotFoundError(f"Table d'apprentissage absente : {chemin}")
    table = pd.read_csv(chemin, dtype={"CONTRAT_CLIENT": "string"})
    colonnes_requises = {"CONTRAT_CLIENT", "CHURN"}
    manquantes = colonnes_requises - set(table.columns)
    if manquantes:
        raise ValueError(f"Colonnes requises absentes : {sorted(manquantes)}")

    y = pd.to_numeric(table["CHURN"], errors="raise").astype(int)
    if set(y.unique()) != {0, 1}:
        raise ValueError("La cible CHURN doit contenir les deux classes 0 et 1.")

    X = table.drop(columns=["CONTRAT_CLIENT", "CHURN"])
    if "STATUT" in X.columns:
        raise ValueError("STATUT définit la cible et ne doit pas être un prédicteur.")
    mois_cible = [
        colonne
        for colonne in X.columns
        if any(mois in colonne for mois in ("AVR", "MAI", "04/2026", "05/2026"))
    ]
    if mois_cible:
        raise ValueError(f"Prédicteurs issus de la période cible détectés : {mois_cible}")
    if X.empty:
        raise ValueError("Aucun prédicteur disponible dans la table.")
    return X, y


def _creer_pipeline(
    colonnes_numeriques: list[str],
    colonnes_categorielles: list[str],
    modele,
) -> Pipeline:
    numeriques = Pipeline(
        [
            ("imputation", SimpleImputer(strategy="median")),
            ("normalisation", StandardScaler()),
        ]
    )
    categories = Pipeline(
        [
            ("imputation", SimpleImputer(strategy="most_frequent")),
            (
                "encodage",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
            ),
        ]
    )
    pretraitement = ColumnTransformer(
        [
            ("numeriques", numeriques, colonnes_numeriques),
            ("categories", categories, colonnes_categorielles),
        ],
        remainder="drop",
    )
    return Pipeline(
        [
            ("pretraitement", pretraitement),
            ("modele", modele),
        ]
    )


def _creer_modeles(
    colonnes_numeriques: list[str],
    colonnes_categorielles: list[str],
) -> dict[str, Pipeline]:
    specifications = {
        "LogisticRegression": LogisticRegression(
            class_weight="balanced",
            max_iter=1000,
            random_state=GRAINE_ALEATOIRE,
        ),
        "RandomForestClassifier": RandomForestClassifier(
            n_estimators=100,
            min_samples_leaf=5,
            class_weight="balanced_subsample",
            random_state=GRAINE_ALEATOIRE,
            n_jobs=1,
        ),
        "HistGradientBoostingClassifier": HistGradientBoostingClassifier(
            max_iter=100,
            max_leaf_nodes=15,
            class_weight="balanced",
            random_state=GRAINE_ALEATOIRE,
        ),
    }
    return {
        nom: _creer_pipeline(
            colonnes_numeriques,
            colonnes_categorielles,
            modele,
        )
        for nom, modele in specifications.items()
    }


def entrainer_et_comparer(
    chemin_table: str | Path = CHEMIN_TABLE,
    chemin_modele: str | Path = CHEMIN_MODELE,
    n_folds: int = N_FOLDS,
) -> tuple[pd.DataFrame, str, Path]:
    """Évalue les pipelines puis sauvegarde le meilleur selon l'AUC moyenne."""
    X, y = _charger_donnees(chemin_table)
    if y.value_counts().min() < n_folds:
        raise ValueError(
            f"La classe minoritaire doit avoir au moins {n_folds} contrats "
            "pour la validation croisée stratifiée."
        )

    colonnes_numeriques = X.select_dtypes(include="number").columns.tolist()
    colonnes_categorielles = X.select_dtypes(exclude="number").columns.tolist()
    if not colonnes_numeriques and not colonnes_categorielles:
        raise ValueError("Aucune variable numérique ou catégorielle à entraîner.")

    modeles = _creer_modeles(colonnes_numeriques, colonnes_categorielles)
    validation = StratifiedKFold(
        n_splits=n_folds,
        shuffle=True,
        random_state=GRAINE_ALEATOIRE,
    )
    scores = {
        "AUC": "roc_auc",
        "RAPPEL": make_scorer(recall_score, zero_division=0),
        "PRECISION": make_scorer(precision_score, zero_division=0),
        "F1": make_scorer(f1_score, zero_division=0),
    }

    lignes = []
    for nom, pipeline in modeles.items():
        resultat = cross_validate(
            pipeline,
            X,
            y,
            cv=validation,
            scoring=scores,
            n_jobs=1,
            error_score="raise",
        )
        ligne = {"MODELE": nom}
        for metrique in scores:
            valeurs = resultat[f"test_{metrique}"]
            ligne[f"{metrique}_MOYEN"] = valeurs.mean()
            ligne[f"{metrique}_ECART_TYPE"] = valeurs.std()
        lignes.append(ligne)

    comparaison = pd.DataFrame(lignes).sort_values(
        "AUC_MOYEN", ascending=False
    ).reset_index(drop=True)
    meilleur_nom = comparaison.loc[0, "MODELE"]
    meilleur_pipeline = modeles[meilleur_nom].fit(X, y)

    chemin_modele = Path(chemin_modele)
    chemin_modele.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(meilleur_pipeline, chemin_modele)
    return comparaison, meilleur_nom, chemin_modele


def main() -> None:
    comparaison, meilleur_nom, chemin_modele = entrainer_et_comparer()
    print("Résultats de validation croisée stratifiée :")
    print(comparaison.to_string(index=False, float_format=lambda valeur: f"{valeur:.4f}"))
    print(f"Meilleur modèle (AUC moyenne) : {meilleur_nom}")
    print(f"Pipeline complet sauvegardé : {chemin_modele}")


if __name__ == "__main__":
    main()
