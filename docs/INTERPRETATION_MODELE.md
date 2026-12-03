# Seuil et interprétation du modèle

## Périmètre et méthode

Les tickets 5 et 6 utilisent les mêmes partitions stratifiées : 60 % pour l'entraînement, 20 % pour la validation du seuil et 20 % pour le test final (graine 42). La validation croisée et la sélection du modèle sont limitées à train. Le seuil est choisi sur validation; le test n'intervient ni dans le choix du modèle ni dans celui du seuil. Les valeurs sont partagées par `separer_donnees` dans `src/train_models.py`.

La cible reste la proposition `A_STATUT_SD` (statut S/D) et doit toujours être validée par l'encadrante. Les coûts ci-dessous sont des exemples en unités de coût relatives, pas des montants métier ni une devise validée.

## Seuil déterminé par les coûts

Paramètres modifiables en haut du notebook :

- coût d'un client perdu : **100 unités**;
- coût d'une offre de rétention : **10 unités**.

Avec l'hypothèse simplificatrice qu'une offre empêche toujours le départ d'un client ciblé, le seuil théorique de décision est :

`coût offre / coût client perdu = 10 / 100 = 0,10`.

Le notebook compare ce repère à un seuil choisi en minimisant le coût simulé sur le jeu de validation. Le coût est calculé ainsi :

`nombre d'offres × coût offre + départs manqués × coût client perdu`.

Avec la séparation corrigée, le seuil minimisant le coût de validation est **0,75657**. Le seuil théorique de 0,10 produit un coût test de 49 470 unités, supérieur au scénario sans offre; le seuil appris est évalué sur le test sans y être réajusté.

### Résultats sur le test

| Indicateur | Résultat |
|---|---:|
| Contrats test | 9 956 |
| AUC | 0,8895 |
| Seuil retenu sur validation | 0,75657 |
| Offres ciblées | 1 088 |
| Précision | 0,254 |
| Rappel | 0,626 |
| F1 | 0,361 |
| Coût estimé avec offres | 27 380 unités |
| Coût sans offre | 44 100 unités |
| Coût avec seuil théorique 0,10 | 49 470 unités |

Dans cette simulation, environ 25 % des contrats ciblés correspondent à un churn observé selon la cible provisoire, et 63 % des churns du test sont repérés. Le coût simulé est inférieur au scénario sans offre **uniquement sous les coûts et l'hypothèse d'efficacité choisis**.

## Importance des variables — permutation

Sur le jeu de test, chaque variable est permutée cinq fois. Le tableau indique la baisse moyenne de l'AUC : plus elle est élevée, plus le modèle dépendait de cette information sur cet échantillon.

| Variable | Baisse moyenne d'AUC |
|---|---:|
| `MONTANT_RECHARGE_MAR` | 0,0644 |
| `MONTANT_BONUS_RECHARGE_MAR` | 0,0191 |
| `MONTANT_RECHARGE_TOTAL_JAN_MAR` | 0,0057 |
| `NBR_RECHARGE_MAR` | 0,0048 |
| `DUREE_VOIX_TOTAL_JAN_MAR` | 0,0031 |
| `MONTANT_BONUS_RECHARGE_TOTAL_JAN_MAR` | 0,0030 |

Le montant des recharges de mars contribue le plus au classement du modèle sur cet échantillon. Cette mesure ne donne pas le sens de l'association et ne prouve pas une causalité; des variables corrélées peuvent aussi partager l'information.

## Limites à valider avant usage opérationnel

- **Coûts illustratifs :** remplacer 100 et 10 par des valeurs métier validées. Les unités doivent être cohérentes entre coût de départ et coût d'offre.
- **Efficacité de l'offre :** le calcul suppose que chaque offre envoyée empêche le départ du client ciblé. Si les offres ne fonctionnent pas toujours, leur taux de succès doit être intégré au calcul.
- **Probabilités :** le seuil théorique 0,10 suppose des probabilités correctement calibrées. Le modèle a été entraîné avec pondération des classes; vérifier sa calibration avant d'interpréter ses probabilités comme un risque absolu.
- **Seuil appris sur validation :** il minimise le coût estimé sur une seule partition de validation et peut varier sur une autre période ou population. Le résultat test ne garantit pas un gain futur.
- **Définition cible :** le statut S/D et sa date d'effet restent à valider. Les métriques mesurent la prédiction de cette étiquette provisoire, pas une définition métier confirmée du churn.
- **Interprétation :** l'importance par permutation décrit la contribution prédictive dans cet échantillon; elle ne prouve ni causalité ni qu'une intervention sur la variable changera le churn.

Le notebook trace la courbe précision-rappel sur le test, indique le seuil retenu et produit les importances par permutation. Aucun seuil ne doit être appliqué en production avant validation des coûts, de la définition du churn et de l'efficacité des offres.
