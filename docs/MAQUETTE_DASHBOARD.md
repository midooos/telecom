# Maquette du dashboard churn télécom

## Périmètre et modèle de données proposé

Les modèles ci-dessous correspondent aux modèles Gold déclarés dans le projet dbt; ils sont destinés au schéma `TELECOM_CHURN.BUSINESS`. Les faits conservent le grain des lignes source. Les marts sont des agrégats mensuels. `SCORES_CHURN` est la table cible du script de scoring. `fct_activations` est proposé pour la page d'activations, car aucun fait Gold d'activations n'est actuellement défini.

| Table BUSINESS | Grain | Colonnes utiles |
|---|---|---|
| `dim_client` | Une ligne par contrat vu dans le parc ou dans les faits | `CLIENT_KEY`, `CONTRACT_CLIENT`, `COMMERCIAL_OFFER`, `CUSTOMER_SEGMENT`, `ACTIVATION_TIMESTAMP`, `STATUS` |
| `dim_offre` | Une ligne par libellé d'offre source | `OFFER_KEY`, `OFFER_NAME` |
| `dim_temps` | Un mois | `MONTH_DATE`, `YEAR_NUMBER`, `MONTH_NUMBER`, `MONTH_NAME`, `QUARTER_NUMBER` |
| `fct_data_usage` | Une ligne source DATA | `SOURCE_ID`, `CLIENT_KEY`, `OFFER_KEY`, `MONTH_DATE`, `TRAFFIC_TYPE`, `TAXATION`, `CALL_NETWORK`, `UNIT_COUNT`, `VOLUME`, `TOTAL_COST` |
| `fct_refills` | Une ligne source Refill | `SOURCE_ID`, `CLIENT_KEY`, `OFFER_KEY`, `MONTH_DATE`, `REFILL_TYPE`, `REFILL_COUNT`, `REFILL_AMOUNT`, `REFILL_BONUS_AMOUNT` |
| `fct_traffic` | Une ligne source TRAFIC | `SOURCE_ID`, `CLIENT_KEY`, `OFFER_KEY`, `MONTH_DATE`, `TRAFFIC_TYPE_CODE`, `TAXATION`, `CALL_NETWORK`, `TRAFFIC_DESTINATION`, `CALL_COUNT`, `CALL_DURATION`, `TOTAL_COST` |
| `mart_monthly_usage` | Mois × source | `MONTH_DATE`, `DATASET`, `TOTAL_UNITS`, `TOTAL_VOLUME`, `TOTAL_COST` |
| `mart_segment_monthly` | Mois × segment | `MONTH_DATE`, `CUSTOMER_SEGMENT`, `TOTAL_UNITS`, `TOTAL_VOLUME`, `TOTAL_COST` |
| `mart_offer_monthly` | Mois × libellé d'offre × source | `MONTH_DATE`, `OFFER_NAME`, `DATASET`, `TOTAL_COST` |
| `SCORES_CHURN` | Une ligne par contrat et date de calcul | `CONTRAT_CLIENT`, `PROBA_CHURN`, `SEGMENT_RISQUE`, `DATE_CALCUL` |
| `fct_activations` (à ajouter) | Une ligne source Activation | `SOURCE_ID`, `CLIENT_KEY`, `OFFER_KEY`, `MONTH_DATE`, `USSD_SERVICE_CODE`, `USSD_SERVICE`, `USSD_SERVICE_OPTION`, `ACTIVATION_COUNT`, `TOTAL_COST` |

`SCORES_CHURN` est écrite par le script vers `TELECOM_CHURN.BUSINESS.SCORES_CHURN` seulement avec l'option `--snowflake`. Les alias des modèles dbt sont en anglais même lorsque les en-têtes source sont en français.

Les faits se relient à `dim_client`, `dim_offre` et `dim_temps` par leurs clés (`CLIENT_KEY`, `OFFER_KEY`) et `MONTH_DATE`. `dim_offre` rassemble les libellés exacts issus des différentes sources sans harmonisation métier; le filtre commun d'offre ne garantit donc pas que deux libellés proches désignent la même offre. La table de score se relie à `dim_client` via `CONTRAT_CLIENT` / `CONTRACT_CLIENT`. Utiliser des jointures gauches et suivre les clés de faits non rapprochées pour ne pas masquer les contrats sans événement. Confirmer les unités avant de sommer ou comparer les montants. Dans `mart_monthly_usage`, `TOTAL_COST` pour `DATASET='REFILL'` correspond à `REFILL_AMOUNT` dans le modèle actuel; vérifier ce nom avec l'équipe avant de l'afficher comme un coût.

## Pages

### 1. Vue d'ensemble du parc

- **Indicateurs :** contrats distincts (`CONTRACT_CLIENT`), répartition par `CUSTOMER_SEGMENT`, `COMMERCIAL_OFFER` et `STATUS`; contrats avec activité observée dans chaque fait.
- **Graphiques :** cartes KPI; barres des contrats par `CUSTOMER_SEGMENT`, `COMMERCIAL_OFFER` et `STATUS`; courbe mensuelle de couverture des sources.
- **Filtres :** segment, offre commerciale; mois pour la couverture d'activité.
- **Tables/champs :** `dim_client` (`CONTRACT_CLIENT`, `CUSTOMER_SEGMENT`, `COMMERCIAL_OFFER`, `STATUS`), `dim_temps` (`MONTH_DATE`) et clés client/mois des faits.
- **Croquis :**

  ```text
  [Contrats] [Segments] [Statuts] [Couverture]
  [Répartition par segment   ] [Répartition par offre]
  [Activité observée par source et par mois       ]
  ```

### 2. Consommation data

- **Indicateurs :** somme de `VOLUME`, somme de `UNIT_COUNT`, contrats actifs distincts. Afficher `TOTAL_COST` séparément, avec son unité à confirmer.
- **Graphiques :** évolution mensuelle du volume et du nombre; barres par offre ou `TRAFFIC_TYPE`; tableau des principaux contrats si l'accès est autorisé.
- **Filtres :** segment, offre, mois.
- **Tables/champs :** `fct_data_usage` (`MONTH_DATE`, `CLIENT_KEY`, `OFFER_KEY`, `TRAFFIC_TYPE`, `UNIT_COUNT`, `VOLUME`, `TOTAL_COST`), `dim_client`, `dim_offre`, `dim_temps`, `mart_monthly_usage`.
- **Croquis :**

  ```text
  [Volume total] [NBRE] [Contrats actifs]
  [Volume et NBRE par mois                     ]
  [Répartition par offre] [Détail par contrat  ]
  ```

### 3. Recharges

- **Indicateurs :** somme de `REFILL_COUNT`, `REFILL_AMOUNT`, `REFILL_BONUS_AMOUNT`, contrats avec recharge.
- **Graphiques :** évolution mensuelle des montants et du nombre; répartition par `REFILL_TYPE`; tableau des montants par contrat.
- **Filtres :** segment, offre, mois, type de recharge.
- **Tables/champs :** `fct_refills` (`MONTH_DATE`, `CLIENT_KEY`, `OFFER_KEY`, `REFILL_TYPE`, `REFILL_COUNT`, `REFILL_AMOUNT`, `REFILL_BONUS_AMOUNT`), `dim_client`, `dim_offre`, `dim_temps`, `mart_monthly_usage`, `mart_offer_monthly`.
- **Croquis :**

  ```text
  [Nombre de recharges] [Montant] [Bonus]
  [Montants par mois       ] [Par type de recharge]
  [Détail par segment, offre et contrat          ]
  ```

### 4. Trafic voix et SMS

- **Indicateurs :** appels et durée voix, SMS, contrats actifs; `TOTAL_COST` affiché séparément, unité à confirmer.
- **Graphiques :** évolution mensuelle appels/durée/SMS; répartition par `TRAFFIC_TYPE_CODE`, réseau ou destination.
- **Filtres :** segment, offre, mois, type de trafic.
- **Tables/champs :** `fct_traffic` (`MONTH_DATE`, `CLIENT_KEY`, `OFFER_KEY`, `TRAFFIC_TYPE_CODE`, `CALL_NETWORK`, `TRAFFIC_DESTINATION`, `CALL_COUNT`, `CALL_DURATION`, `TOTAL_COST`), `dim_client`, `dim_offre`, `dim_temps`, `mart_monthly_usage`.
- **Croquis :**

  ```text
  [Appels voix] [Durée voix] [SMS] [Contrats actifs]
  [Évolution mensuelle par type de trafic           ]
  [Réseau et destination] [Détail par contrat       ]
  ```

  Pour isoler les SMS, filtrer `TRAFFIC_TYPE_CODE='SMS'`; pour les appels et leur durée, utiliser le type voix. La durée source est vide pour les SMS et ne doit pas être interprétée comme une durée nulle pour les autres types.

### 5. Activations de services

- **Indicateurs :** somme de `ACTIVATION_COUNT`, contrats avec activation; `TOTAL_COST` séparé, unité à confirmer.
- **Graphiques :** évolution mensuelle; activations par `USSD_SERVICE` et `USSD_SERVICE_OPTION`.
- **Filtres :** segment, offre, mois, service.
- **Tables/champs :** modèle proposé `fct_activations` (`MONTH_DATE`, `CLIENT_KEY`, `OFFER_KEY`, `USSD_SERVICE_CODE`, `USSD_SERVICE`, `USSD_SERVICE_OPTION`, `ACTIVATION_COUNT`, `TOTAL_COST`), `dim_client`, `dim_offre`, `dim_temps`. Ce fait doit être ajouté au modèle Gold avant de construire la page.
- **Croquis :**

  ```text
  [Activations] [Services utilisés] [Contrats concernés]
  [Activations par mois       ] [Top services          ]
  [Détail par segment, offre et option                   ]
  ```

### 6. Churn et clients à risque

- **Indicateurs :** contrats par `SEGMENT_RISQUE`, probabilité moyenne; nombre et taux de contrats au statut S/D uniquement si la définition du churn est validée.
- **Graphiques :** répartition faible/moyen/élevé; histogramme des probabilités; tableau des contrats à risque avec `PROBA_CHURN` et `DATE_CALCUL`.
- **Filtres :** segment, offre commerciale; date de calcul des scores. Un filtre de mois d'activité ne doit pas être confondu avec la date de calcul du score.
- **Tables/champs :** `SCORES_CHURN` (`CONTRAT_CLIENT`, `PROBA_CHURN`, `SEGMENT_RISQUE`, `DATE_CALCUL`) jointe à `dim_client` (`CONTRACT_CLIENT`, `CUSTOMER_SEGMENT`, `COMMERCIAL_OFFER`, `STATUS`).
- **Croquis :**

  ```text
  [Scores calculés] [Risque élevé] [Statuts S/D*]
  [Répartition des segments de risque]
  [Contrats à risque : contrat | probabilité | segment | date]
  * Statuts à interpréter après validation métier
  ```

La cible `STATUT = S ou D` est encore **À VALIDER**; le fichier parc ne fournit pas de date d'effet du statut. Ne pas présenter les statuts comme des départs survenus dans une période précise, ni comme une série temporelle de churn, avant confirmation. Les seuils de segment de risque du script sont provisoires. Les scores actuels correspondent à une date de calcul; ils ne constituent pas un historique mensuel de risque.

## Questions à valider avec l'équipe et l'encadrante

1. La définition provisoire du churn par `STATUT` S/D est-elle correcte, et quelle est la date d'effet de ces statuts?
2. Le grain et les modèles Gold existants (`fct_data_usage`, `fct_refills`, `fct_traffic`, dimensions et marts) conviennent-ils au dashboard, et faut-il ajouter le fait `fct_activations`?
3. Le regroupement des libellés exacts dans `dim_offre` suffit-il, ou faut-il une harmonisation métier des offres?
4. Quelles sont les unités de `VOLUME`, `COUT_TOTAL`, `COUT_TTC` et `MONTANT_BONUS_RECHARGE`, et quelles règles appliquer aux valeurs manquantes d'activation?
5. Quels seuils faible/moyen/élevé, filtres d'accès aux identifiants et fréquence de recalcul des scores faut-il valider avant diffusion?
