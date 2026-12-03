"""Construction de la table d'apprentissage churn."""

from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFINITION_CIBLE = "A_STATUT_SD"
DEFINITIONS_CIBLES = {
    "A_STATUT_SD",
    "B_SANS_ACTIVITE_AVR_MAI",
    "C_STATUT_SD_SANS_ACTIVITE_AVR_MAI",
}
MOIS_OBSERVATION = ["01/2026", "02/2026", "03/2026"]
MOIS_CIBLE = ["04/2026", "05/2026"]
MOIS_TOUTE_PERIODE = MOIS_OBSERVATION + MOIS_CIBLE
LIBELLES_MOIS = {
    "01/2026": "JAN",
    "02/2026": "FEV",
    "03/2026": "MAR",
}
GRAINE_ALEATOIRE = 42
TAILLE_TEST = 0.2


def _lire_source(chemin: Path, colonnes: list[str]) -> pd.DataFrame:
    if not chemin.is_file():
        raise FileNotFoundError(f"Fichier source requis absent : {chemin}")
    return pd.read_csv(
        chemin,
        sep="|",
        dtype=str,
        keep_default_na=False,
        usecols=colonnes,
    )


def _convertir_mesures(
    source: pd.DataFrame,
    mesures: list[str],
    nom_source: str,
    blancs_autorises: set[str] | None = None,
) -> None:
    blancs_autorises = blancs_autorises or set()
    for mesure in mesures:
        valeurs = source[mesure].str.strip()
        numerique = pd.to_numeric(valeurs, errors="coerce")
        invalide = valeurs.ne("") & numerique.isna()
        if invalide.any():
            raise ValueError(
                f"{nom_source}.{mesure} contient {int(invalide.sum())} "
                "valeur(s) non numérique(s)."
            )
        vide = valeurs.eq("")
        if vide.any() and mesure not in blancs_autorises:
            raise ValueError(
                f"{nom_source}.{mesure} contient {int(vide.sum())} "
                "valeur(s) vide(s) inattendue(s)."
            )
        source[mesure] = numerique.fillna(0)


def _agreger_source_mensuelle(
    chemin: Path,
    mesures: list[str],
) -> pd.DataFrame:
    colonnes = ["MOIS_YEAR", "CONTRAT_CLIENT", *mesures]
    source = _lire_source(chemin, colonnes)
    source = source[source["MOIS_YEAR"].isin(MOIS_TOUTE_PERIODE)].copy()
    _convertir_mesures(source, mesures, chemin.name)
    return source.groupby(
        ["CONTRAT_CLIENT", "MOIS_YEAR"], as_index=False
    )[mesures].sum()


def _agreger_trafic(chemin: Path) -> pd.DataFrame:
    colonnes = [
        "MOIS_YEAR",
        "CONTRAT_CLIENT",
        "CODE_TYPE_TRAFIC",
        "NBR_APPEL",
        "DUREE_APPEL",
    ]
    mesures = [
        "APPELS_VOIX",
        "DUREE_VOIX",
        "SMS",
        "ACTIVITE_TRAFIC",
    ]
    if not chemin.is_file():
        raise FileNotFoundError(f"Fichier source requis absent : {chemin}")

    agregats = []
    for bloc in pd.read_csv(
        chemin,
        sep="|",
        dtype=str,
        keep_default_na=False,
        usecols=colonnes,
        chunksize=200_000,
    ):
        bloc = bloc[bloc["MOIS_YEAR"].isin(MOIS_TOUTE_PERIODE)].copy()
        if bloc.empty:
            continue
        _convertir_mesures(
            bloc,
            ["NBR_APPEL", "DUREE_APPEL"],
            chemin.name,
            blancs_autorises={"DUREE_APPEL"},
        )
        types = bloc["CODE_TYPE_TRAFIC"].str.strip().str.upper()
        bloc["APPELS_VOIX"] = bloc["NBR_APPEL"].where(types.eq("VOIX"), 0)
        bloc["DUREE_VOIX"] = bloc["DUREE_APPEL"].where(types.eq("VOIX"), 0)
        bloc["SMS"] = bloc["NBR_APPEL"].where(types.eq("SMS"), 0)
        bloc["ACTIVITE_TRAFIC"] = (
            bloc["NBR_APPEL"].gt(0) | bloc["DUREE_APPEL"].gt(0)
        ).astype("int8")
        agregats.append(
            bloc.groupby(
                ["CONTRAT_CLIENT", "MOIS_YEAR"], as_index=False
            )[mesures].sum()
        )

    if not agregats:
        return pd.DataFrame(columns=["CONTRAT_CLIENT", "MOIS_YEAR", *mesures])
    return (
        pd.concat(agregats, ignore_index=True)
        .groupby(["CONTRAT_CLIENT", "MOIS_YEAR"], as_index=False)[mesures]
        .sum()
    )


def _ajouter_mesure_mensuelle(
    table: pd.DataFrame,
    source: pd.DataFrame,
    mesure: str,
    prefixe: str,
) -> None:
    if source.empty:
        large = pd.DataFrame(0, index=table.index, columns=MOIS_OBSERVATION)
    else:
        large = source.pivot(
            index="CONTRAT_CLIENT",
            columns="MOIS_YEAR",
            values=mesure,
        ).reindex(index=table.index, columns=MOIS_OBSERVATION).fillna(0)

    for mois in MOIS_OBSERVATION:
        table[f"{prefixe}_{LIBELLES_MOIS[mois]}"] = large[mois]
    table[f"{prefixe}_TOTAL_JAN_MAR"] = large.sum(axis=1)
    table[f"{prefixe}_EVOLUTION_JAN_FEV"] = (
        large["02/2026"] - large["01/2026"]
    )
    table[f"{prefixe}_EVOLUTION_FEV_MAR"] = (
        large["03/2026"] - large["02/2026"]
    )


def _construire_cible(
    parc: pd.DataFrame,
    data: pd.DataFrame,
    recharges: pd.DataFrame,
    trafic: pd.DataFrame,
    definition: str,
) -> pd.Series:
    if definition not in DEFINITIONS_CIBLES:
        choix = ", ".join(sorted(DEFINITIONS_CIBLES))
        raise ValueError(f"Définition cible inconnue : {definition}. Choix : {choix}")

    contrats = set(parc["CONTRAT_CLIENT"])
    statut_sd = set(
        parc.loc[parc["STATUT"].isin(["S", "D"]), "CONTRAT_CLIENT"]
    )
    if definition == "A_STATUT_SD":
        churn = statut_sd
    else:
        actifs = set()
        for source, mesures in [
            (data, ["NBRE", "VOLUME"]),
            (recharges, ["NBR_RECHARGE", "MONTANT_RECHARGE"]),
            (trafic, ["ACTIVITE_TRAFIC"]),
        ]:
            periode_cible = source[source["MOIS_YEAR"].isin(MOIS_CIBLE)]
            lignes_actives = periode_cible[
                periode_cible[mesures].gt(0).any(axis=1)
            ]
            actifs.update(lignes_actives["CONTRAT_CLIENT"])
        sans_activite = contrats - actifs
        churn = sans_activite
        if definition == "C_STATUT_SD_SANS_ACTIVITE":
            churn = statut_sd & sans_activite

    return pd.Series(
        parc["CONTRAT_CLIENT"].isin(churn).astype("int8").to_numpy(),
        index=parc["CONTRAT_CLIENT"],
        name="CHURN",
    )


def build_training_table(
    raw_dir: str | Path | None = None,
    definition: str = DEFINITION_CIBLE,
) -> pd.DataFrame:
    """Construit une ligne par contrat avec les variables de janvier à mars."""
    raw_dir = Path(raw_dir) if raw_dir is not None else PROJECT_ROOT / "data" / "raw"
    parc = _lire_source(
        raw_dir / "DATA_PARC_M05.txt",
        [
            "CONTRAT_CLIENT",
            "OFFRE_COMMERCIAL",
            "DESC_SEGMENT_CLIENT",
            "DATE_ACTIVATION",
            "STATUT",
        ],
    )
    if parc["CONTRAT_CLIENT"].eq("").any():
        raise ValueError("DATA_PARC contient un identifiant contrat vide.")
    if parc["CONTRAT_CLIENT"].duplicated().any():
        raise ValueError("DATA_PARC doit contenir une seule ligne par contrat.")

    data = _agreger_source_mensuelle(
        raw_dir / "DATA_DATA_M05.txt", ["NBRE", "VOLUME"]
    )
    recharges = _agreger_source_mensuelle(
        raw_dir / "DATA_Refill_M05.txt",
        ["NBR_RECHARGE", "MONTANT_RECHARGE", "MONTANT_BONUS_RECHARGE"],
    )
    trafic = _agreger_trafic(raw_dir / "DATA_TRAFIC_M05.txt")

    base = parc.set_index("CONTRAT_CLIENT")
    base = base.rename(
        columns={
            "DESC_SEGMENT_CLIENT": "SEGMENT_CLIENT",
        }
    )
    base["SEGMENT_CLIENT"] = base["SEGMENT_CLIENT"].replace("", pd.NA)
    base["OFFRE_COMMERCIAL"] = base["OFFRE_COMMERCIAL"].replace("", pd.NA)

    dates = base["DATE_ACTIVATION"].str.strip()
    activation = pd.Series(pd.NaT, index=base.index, dtype="datetime64[ns]")
    avec_heure = dates.str.len().eq(19)
    sans_heure = dates.str.len().eq(10)
    activation.loc[avec_heure] = pd.to_datetime(
        dates.loc[avec_heure],
        format="%d/%m/%Y %H:%M:%S",
        errors="coerce",
    )
    activation.loc[sans_heure] = pd.to_datetime(
        dates.loc[sans_heure],
        format="%d/%m/%Y",
        errors="coerce",
    )
    if activation.isna().any():
        raise ValueError(
            f"DATA_PARC.DATE_ACTIVATION contient "
            f"{int(activation.isna().sum())} date(s) non interprétable(s)."
        )
    base["ANCIENNETE_ANNEES"] = (
        pd.Timestamp("2026-01-01") - activation
    ).dt.days / 365.25
    base = base.drop(columns=["DATE_ACTIVATION", "STATUT"])

    for mesure in ["NBRE", "VOLUME"]:
        _ajouter_mesure_mensuelle(
            base, data, mesure, f"DATA_{mesure}"
        )
    for mesure in [
        "NBR_RECHARGE",
        "MONTANT_RECHARGE",
        "MONTANT_BONUS_RECHARGE",
    ]:
        _ajouter_mesure_mensuelle(
            base, recharges, mesure, mesure
        )
    for mesure in ["APPELS_VOIX", "DUREE_VOIX", "SMS"]:
        _ajouter_mesure_mensuelle(
            base, trafic, mesure, mesure
        )

    base["CHURN"] = _construire_cible(
        parc, data, recharges, trafic, definition
    )
    table = base.reset_index()
    if table["CONTRAT_CLIENT"].duplicated().any():
        raise ValueError("La table construite contient plusieurs lignes par contrat.")
    return table


def split_train_test(
    table: pd.DataFrame,
    test_size: float = TAILLE_TEST,
    random_state: int = GRAINE_ALEATOIRE,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sépare les contrats en conservant la proportion de churn."""
    if "CHURN" not in table:
        raise ValueError("La table doit contenir la colonne cible CHURN.")
    effectifs = table["CHURN"].value_counts()
    if len(effectifs) != 2 or effectifs.min() < 2:
        raise ValueError(
            "Le split stratifié exige deux classes avec au moins deux contrats "
            "par classe; vérifiez la définition de la cible."
        )
    train, test = train_test_split(
        table,
        test_size=test_size,
        random_state=random_state,
        stratify=table["CHURN"],
    )
    return train.reset_index(drop=True), test.reset_index(drop=True)


def save_training_table(
    table: pd.DataFrame,
    output_path: str | Path | None = None,
) -> Path:
    """Enregistre la table au format CSV."""
    output_path = (
        Path(output_path)
        if output_path is not None
        else PROJECT_ROOT / "data" / "processed" / "table_apprentissage.csv"
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(output_path, index=False)
    return output_path


def main() -> None:
    table = build_training_table()
    train, test = split_train_test(table)
    output_path = save_training_table(table)
    print(f"CSV créé : {output_path}")
    print(f"Table : {table.shape[0]} lignes, {table.shape[1]} colonnes")
    print(f"Taux de churn : {table['CHURN'].mean():.2%}")
    print(f"Apprentissage : {train.shape} | test : {test.shape}")
    print(
        "Taux de churn train/test : "
        f"{train['CHURN'].mean():.2%} / {test['CHURN'].mean():.2%}"
    )
    manquants = table.isna().sum()
    manquants = manquants[manquants > 0]
    print("Valeurs manquantes :")
    print(manquants if not manquants.empty else "aucune")


if __name__ == "__main__":
    main()
