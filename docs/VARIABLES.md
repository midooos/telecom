# Analyse des variables et contrôle des fuites

## Périmètre vérifié

Audit effectué sur `data/processed/table_apprentissage.csv`, construite avec la cible provisoire `A_STATUT_SD` (STATUT S/D). La table contient 49 777 contrats, 53 colonnes, 2 207 positifs (4,43 %), 51 prédicteurs (49 numériques et 2 catégoriels) et aucune valeur manquante. `CONTRAT_CLIENT` est un identifiant et `CHURN` la cible, pas des prédicteurs.

Les AUC univariées sont calculées sur un test stratifié de 9 956 contrats (graine 42). Pour détecter également une association négative forte, le score examiné est `max(AUC, 1 - AUC)`. Le seuil de revue choisi est 0,95.

## Corrélations avec la cible

Les plus fortes corrélations numériques de Pearson (point-bisériales avec la cible binaire) sont modestes et négatives :

| Variable | Corrélation avec CHURN |
|---|---:|
| `APPELS_VOIX_MAR` | -0,1350 |
| `APPELS_VOIX_TOTAL_JAN_MAR` | -0,1329 |
| `MONTANT_RECHARGE_TOTAL_JAN_MAR` | -0,1297 |
| `MONTANT_RECHARGE_MAR` | -0,1288 |
| `APPELS_VOIX_FEV` | -0,1266 |

Dans cette cible provisoire, les statuts S/D sont donc associés à une activité voix et à des montants de recharge plus faibles au premier trimestre. Cette observation est descriptive; elle ne valide ni le sens métier du statut ni une relation causale.

## AUC d'une seule variable

Les cinq meilleures AUC direction-neutres observées sur le test sont :

| Variable | AUC direction-neutre |
|---|---:|
| `DUREE_VOIX_TOTAL_JAN_MAR` | 0,8395 |
| `DUREE_VOIX_MAR` | 0,8385 |
| `APPELS_VOIX_MAR` | 0,8365 |
| `MONTANT_RECHARGE_TOTAL_JAN_MAR` | 0,8361 |
| `APPELS_VOIX_TOTAL_JAN_MAR` | 0,8328 |

Aucune variable numérique ni modalité catégorielle testée n'atteint le seuil exploratoire de 0,95. **Aucune fuite évidente par variable unique n'a été détectée.** Les variables du premier trimestre restent naturellement prédictives d'un statut de départ; leurs AUC élevées ne constituent pas à elles seules une fuite.

## Importance exploratoire

Un pipeline exploratoire `SimpleImputer` + `OneHotEncoder` + `RandomForestClassifier` (100 arbres, profondeur maximale 12, poids de classes équilibrés, graine 42) atteint une AUC test de **0,8915**. Les importances par impureté, regroupées par variable d'origine, sont les plus élevées pour :

| Variable | Importance RF regroupée |
|---|---:|
| `MONTANT_RECHARGE_MAR` | 0,0866 |
| `APPELS_VOIX_MAR` | 0,0688 |
| `MONTANT_RECHARGE_TOTAL_JAN_MAR` | 0,0629 |
| `DUREE_VOIX_TOTAL_JAN_MAR` | 0,0583 |
| `DUREE_VOIX_MAR` | 0,0580 |
| `APPELS_VOIX_TOTAL_JAN_MAR` | 0,0543 |

Il s'agit d'une importance exploratoire, pas d'un modèle final : l'importance par impureté peut favoriser les variables à nombreuses modalités. Les totaux, mesures mensuelles et évolutions sont aussi redondants par construction; leurs importances se répartissent entre variables corrélées.

## Variables exclues des prédicteurs ou non retenues

| Variable ou famille | Traitement | Motif |
|---|---|---|
| `CONTRAT_CLIENT` | Conservé comme clé dans le CSV, retiré de `X` pour l'analyse et l'apprentissage. | Identifiant sans sens comportemental; risque de mémorisation. |
| `STATUT` | Utilisé uniquement pour former `CHURN` avec la définition A; absent des prédicteurs et du CSV final. | Fuite directe puisque cette variable définit la cible. |
| Activité d'avril et mai | Aucune caractéristique de ces mois n'est intégrée à la table. | Ces mois constituent la fenêtre cible et leur usage comme prédicteurs créerait une fuite temporelle. |
| `ACTIVITE_TRAFIC` | Calcul interne éventuel pour les définitions de cible B/C, jamais exporté comme variable explicative. | Pour ces définitions, il décrit l'activité dans la fenêtre cible. |
| `DATE_ACTIVATION` brute | Remplacée par `ANCIENNETE_ANNEES`, calculée au 01/01/2026. | Garder une mesure d'ancienneté interprétable sans utiliser la date brute comme catégorie ou identifiant. |
| `MOIS_YEAR` des sources | Utilisé pour agréger les événements; pas conservé comme prédicteur seul. | C'est une clé temporelle; les mois d'observation sont représentés par les mesures Jan/Fev/Mar. |
| `COUT_TOTAL` et `COUT_TTC` | Non retenus dans cette version de la table. | Hors du périmètre de variables demandé; unités et interprétation de coût à confirmer avant ajout. |
| Lignes détaillées de trafic et offres d'événement | Agrégées par contrat et mois; les catégories de destination, réseau et taxation ne sont pas conservées. | La table requise est au niveau contrat; éviter d'introduire la granularité événementielle dans cette première version. |

## Contrôle temporel

- Les prédicteurs comportementaux présents sont limités à janvier, février et mars 2026; les tendances sont des différences entre ces mois.
- `STATUT` n'est pas présent dans la table d'apprentissage; seul `CHURN` porte la cible provisoire.
- L'identifiant est supprimé des prédicteurs dans le notebook.
- La cible fondée sur le statut reste **À VALIDER** : sa date d'effet n'est pas fournie. Si l'encadrante change la définition, refaire l'analyse avec la nouvelle cible avant de retenir les conclusions.

Le calcul et les graphiques sont reproductibles dans `notebooks/04_variables_fuites.ipynb`, depuis la racine du dépôt, après avoir exécuté le notebook de construction de la table.
