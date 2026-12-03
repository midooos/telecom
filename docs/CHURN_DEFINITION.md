# Définition du churn — À VALIDER

**Proposition de travail pour discussion avec l'encadrante — aucune définition n'est arrêtée.**

## Périmètre temporel et population

- **Population de référence :** les 49 777 contrats distincts de `DATA_PARC_M05.txt`.
- **Période d'observation proposée pour les variables :** janvier à mars 2026.
- **Fenêtre cible proposée :** avril et mai 2026.
- Les fichiers d'activité disponibles couvrent janvier à mai 2026. `DATA_PARC_M05.txt` contient un statut, mais pas de date d'effet de ce statut.

Les taux ci-dessous utilisent tous le même dénominateur, 49 777 contrats. Pour la définition B, une activité est comptée lorsqu'une mesure positive est observée dans DATA_DATA (`NBRE` ou `VOLUME`), DATA_Refill (`NBR_RECHARGE` ou `MONTANT_RECHARGE`) ou DATA_TRAFIC (`NBR_APPEL` ou `DUREE_APPEL`), en avril ou en mai. Une absence dans toutes ces sources pendant les deux mois est la cible positive.

## Définitions possibles et effectifs observés

| Option | Définition proposée du churn | Churn | Taux | Avantages | Limites |
|---|---|---:|---:|---|---|
| **A — statut** | `STATUT` vaut `S` ou `D` dans DATA_PARC | 2 207 (2 021 S + 186 D) | **4,43 %** | Définition directe, non vide et disponible pour l'ensemble du parc. | La signification de S et D et la date à laquelle le statut s'applique ne sont pas documentées. Un statut pris après la fenêtre cible ne prouverait pas un départ en avril-mai. |
| **B — absence d'activité** | Aucune activité data, recharge ou trafic observée en avril **et** en mai | 0 | **0,00 %** | Définit le churn par un comportement mesurable dans la fenêtre cible, sans utiliser le statut. | Non exploitable avec la couverture actuelle : les 49 777 contrats du parc ont au moins une recharge positive enregistrée en mai dans DATA_Refill. Cette définition produit donc une cible entièrement négative. |
| **C — combinaison stricte** | `STATUT` vaut `S` ou `D` **et** aucune activité data, recharge ou trafic en avril et mai | 0 | **0,00 %** | Exige à la fois un statut de départ et une absence d'activité, ce qui pourrait être plus spécifique. | Hérite du problème de couverture de B et ne conserve ici aucun contrat churné. Elle dépend aussi de la validation de la signification et de la date des statuts. |

### Détail utile pour interpréter B

2 463 contrats du parc n'ont aucune activité positive observée dans les trois sources en avril. En revanche, chacun des 49 777 contrats du parc apparaît avec une recharge positive en mai; ainsi, personne ne satisfait le critère d'absence pendant **les deux** mois. Le fichier DATA_Refill contient 50 000 contrats distincts en mai, dont les 49 777 du parc; le comptage repose sur `NBR_RECHARGE > 0` ou `MONTANT_RECHARGE > 0`, pas uniquement sur la présence d'une ligne.

## Recommandation à valider

**Soumettre l'option A comme définition provisoire**, sous réserve que l'encadrante confirme que S et/ou D signifient bien un départ et que le statut de DATA_PARC est mesuré au plus tard à la fin de mai 2026. C'est la seule des trois options qui donne actuellement une cible non vide et calculable pour tous les contrats.

Ce n'est pas une décision finale : sans date d'effet, A ne permet pas de confirmer que les départs ont eu lieu dans la fenêtre avril-mai. Si cette temporalité n'est pas confirmée, il faut différer la définition plutôt que présenter le taux de 4,43 % comme un taux de churn validé. B et C ne deviennent envisageables que si la couverture de DATA_Refill ou la règle métier d'activité est clarifiée.

Si A est retenue, `STATUT` devra être exclu des variables explicatives de la table d'apprentissage, car il définit directement la cible.

## Questions à poser à l'encadrante

1. Que signifient précisément les statuts S et D? Les deux représentent-ils un churn, ou l'un correspond-il à une suspension/résiliation temporaire?
2. À quelle date le statut de DATA_PARC_M05 est-il valable? Existe-t-il une date d'effet permettant d'identifier les départs survenus entre avril et mai 2026?
3. DATA_Refill enregistre-t-il bien une recharge effective pour chacun des contrats présents en mai? Si oui, quelle source ou règle métier permet de repérer une absence réelle d'activité, et comment traiter les clients réactivés?

## Calcul reproductible

Code exécuté sur les fichiers bruts depuis la racine du dépôt. Les lectures utilisent `dtype=str`, suivies d'une conversion explicite des mesures; DATA_TRAFIC est limité aux colonnes nécessaires et traité par blocs.

```python
from pathlib import Path

import pandas as pd

RAW = Path("data/raw")
MOIS_CIBLES = ["04/2026", "05/2026"]

parc = pd.read_csv(
    RAW / "DATA_PARC_M05.txt",
    sep="|",
    dtype=str,
    keep_default_na=False,
    usecols=["CONTRAT_CLIENT", "STATUT"],
)
contrats = set(parc["CONTRAT_CLIENT"])
statut_sd = set(parc.loc[parc["STATUT"].isin(["S", "D"]), "CONTRAT_CLIENT"])
activite = {mois: set() for mois in MOIS_CIBLES}

data = pd.read_csv(
    RAW / "DATA_DATA_M05.txt",
    sep="|",
    dtype=str,
    keep_default_na=False,
    usecols=["MOIS_YEAR", "CONTRAT_CLIENT", "NBRE", "VOLUME"],
)
data = data[data["MOIS_YEAR"].isin(MOIS_CIBLES)].copy()
for colonne in ["NBRE", "VOLUME"]:
    data[colonne] = pd.to_numeric(data[colonne], errors="coerce").fillna(0)
for mois, lignes in data.groupby("MOIS_YEAR"):
    actives = lignes[(lignes["NBRE"] > 0) | (lignes["VOLUME"] > 0)]
    activite[mois].update(actives["CONTRAT_CLIENT"])

recharges = pd.read_csv(
    RAW / "DATA_Refill_M05.txt",
    sep="|",
    dtype=str,
    keep_default_na=False,
    usecols=["MOIS_YEAR", "CONTRAT_CLIENT", "NBR_RECHARGE", "MONTANT_RECHARGE"],
)
recharges = recharges[recharges["MOIS_YEAR"].isin(MOIS_CIBLES)].copy()
for colonne in ["NBR_RECHARGE", "MONTANT_RECHARGE"]:
    recharges[colonne] = pd.to_numeric(recharges[colonne], errors="coerce").fillna(0)
for mois, lignes in recharges.groupby("MOIS_YEAR"):
    actives = lignes[
        (lignes["NBR_RECHARGE"] > 0) | (lignes["MONTANT_RECHARGE"] > 0)
    ]
    activite[mois].update(actives["CONTRAT_CLIENT"])

colonnes_trafic = [
    "MOIS_YEAR", "CONTRAT_CLIENT", "NBR_APPEL", "DUREE_APPEL"
]
for bloc in pd.read_csv(
    RAW / "DATA_TRAFIC_M05.txt",
    sep="|",
    dtype=str,
    keep_default_na=False,
    usecols=colonnes_trafic,
    chunksize=200_000,
):
    bloc = bloc[bloc["MOIS_YEAR"].isin(MOIS_CIBLES)].copy()
    for colonne in ["NBR_APPEL", "DUREE_APPEL"]:
        bloc[colonne] = pd.to_numeric(bloc[colonne], errors="coerce").fillna(0)
    actives = bloc[(bloc["NBR_APPEL"] > 0) | (bloc["DUREE_APPEL"] > 0)]
    for mois, lignes in actives.groupby("MOIS_YEAR"):
        activite[mois].update(lignes["CONTRAT_CLIENT"])

sans_activite = contrats - (activite["04/2026"] | activite["05/2026"])
combinaison = statut_sd & sans_activite
effectifs = {
    "A": len(statut_sd),
    "B": len(sans_activite),
    "C": len(combinaison),
}
for definition, nombre in effectifs.items():
    print(definition, nombre, round(100 * nombre / len(contrats), 2), "%")
```

Le calcul donne A : 2 207 contrats (4,43 %), B : 0 (0,00 %) et C : 0 (0,00 %). À revalider avec l'encadrante avant d'utiliser la cible pour l'apprentissage.
