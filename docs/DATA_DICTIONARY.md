# Dictionnaire de données

Les modèles silver sont dans `CLEANED`; les dimensions, faits et vues de
dashboard sont dans `BUSINESS`. Les définitions détaillées par colonne figurent
dans les fichiers `dbt/models/silver/*.yml` et `dbt/models/gold/*.yml`.

## Tables de faits et mart

| Modèle | Grain | Description |
|---|---|---|
| `fct_data_usage` | Une ligne source DATA | Mesures mensuelles de consommation, volume et coût. |
| `fct_refills` | Une ligne source Refill | Nombre, montant et bonus de recharge. |
| `fct_traffic` | Une ligne source TRAFIC | Nombre, durée nullable et coût du trafic. |
| `mart_monthly_usage` | Mois × jeu de données | Agrégats mensuels de volumes et coûts. |
| `mart_segment_monthly` | Mois × segment | Agrégats de consommation et coût par segment. |
| `mart_offer_monthly` | Mois × offre × jeu de données | Montants agrégés par offre et source. |

Les noms des mesures des marts précisent leurs colonnes; `TOTAL_VOLUME` est
NULL lorsque la source ne fournit pas de volume comparable (recharges).

## Dimensions

| Modèle | Clé | Description |
|---|---|---|
| `dim_client` | `client_key` | Clé déterministe du contrat; couvre PARC et les contrats référencés par les faits. |
| `dim_offre` | `offer_key` | Clé déterministe du libellé d'offre source, sans harmonisation métier. |
| `dim_temps` | `month_date` | Premier jour des mois présents dans les jeux de données. |

Les clés techniques des lignes source sont conservées sous `source_id`. Les
identifiants client, offres et segments restent ceux fournis par les sources.
