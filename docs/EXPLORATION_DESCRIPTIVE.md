# Exploration descriptive croisée

Périmètre : cinq fichiers bruts, janvier à mai 2026. Les indicateurs d'activité sont agrégés par contrat avant les comparaisons. L'ancienneté est mesurée au 31 mai 2026. Pour DATA_TRAFIC, seules les colonnes utiles sont lues par blocs, puis agrégées par contrat, mois et type de trafic.

## Cinq constats chiffrés

1. **Le parc comprend 49 777 contrats distincts.** 47 570 sont en statut A (95,57 %), 2 021 en S (4,06 %) et 186 en D (0,37 %). Le segment `Residentiels` représente 40 496 contrats (81,35 %); huit segments et 63 offres commerciales sont présents.
2. **L'ancienneté est très homogène selon le statut.** Au 31/05/2026, l'ancienneté moyenne est de 15,73 ans pour A, 15,74 pour S et 15,62 pour D; les médianes sont respectivement 15,69, 15,70 et 15,67 ans. Les dates d'activation vont du 01/01/2006 au 17/02/2016.
3. **La consommation data baisse en février puis remonte.** Le volume agrégé passe de 104,56 milliards en janvier à 93,64 milliards en février, puis atteint 114,48 milliards en mai (+22,3 % entre février et mai). L'unité de `VOLUME` n'est pas documentée.
4. **Les recharges progressent entre février et mai.** Le montant agrégé passe de 589 015,03 en février à 715 042,10 en mai (+21,4 %). Le nombre de recharges (`NBR_RECHARGE`) totalise 601 346 en mai. Le fichier couvre 50 000 contrats, dont 223 absents de DATA_PARC.
5. **Le trafic voix et les activations remontent après le creux de février.** Les appels voix agrégés passent de 6 968 160 en février à 8 197 425 en mai (+17,6 %); les SMS passent de 122 537 à 138 511. Les activations USSD (`NBR_ACTIVATION`) passent de 119 354 à 136 262 (+14,2 %) sur la même période. Ces totaux sont des volumes d'enregistrements source et ne renseignent pas sur leur unité métier.

## Comparaison exploratoire des statuts

Les moyennes ci-dessous sont calculées parmi les seuls contrats du statut concernés qui ont une ligne dans la source correspondante. Les effectifs varient beaucoup et ne doivent pas être comparés sans tenir compte de cette couverture.

| Mesure (janvier-mai) | A : n / moyenne par contrat | S : n / moyenne par contrat | D : n / moyenne par contrat |
|---|---:|---:|---:|
| Volume data (`VOLUME`) | 22 364 / 23 180 164 | 513 / 2 155 860 | 53 / 41 673 430 |
| Recharges (`NBR_RECHARGE`) | 47 570 / 57,56 | 2 021 / 18,07 | 186 / 28,63 |
| Appels voix (`NBR_APPEL`) | 47 465 / 795,68 | 1 977 / 119,43 | 75 / 1 129,05 |
| SMS (`NBR_APPEL`) | 47 465 / 13,89 | 1 977 / 1,89 | 75 / 14,49 |

Les profils observés en S ont moins de recharges, d'appels et de SMS en moyenne que ceux en A. En revanche, les moyennes D reposent sur de très petits sous-ensembles (53 contrats avec data et 75 avec trafic). Ces écarts sont descriptifs, pas causaux. L'absence de ligne dans une source n'a pas été interprétée comme une activité nulle.

## Trois hypothèses à vérifier

1. **Le statut S pourrait être associé à une activité plus faible.** Les moyennes observées de recharges (18,07 contre 57,56 en A) et d'appels voix (119,43 contre 795,68) sont nettement inférieures. Vérifier la signification métier de S, sa date d'effet et la couverture des sources avant d'en faire un signal de départ.
2. **Une baisse persistante de l'usage multi-source pourrait précéder un changement de statut.** Les creux de février sont suivis d'une remontée agrégée; étudier les trajectoires individuelles sur davantage de mois pour distinguer saisonnalité et signal de churn.
3. **Le statut D ne semble pas réductible à une faible consommation observée.** Ses moyennes de volume data et d'appels sont élevées, mais calculées sur de petits effectifs. Vérifier si D est un statut de départ, une situation administrative ou un autre événement, et à quelle date il s'applique.

## Limites de lecture

- Les fichiers n'ont pas la même couverture : DATA_DATA relie 22 930 contrats au parc (46,07 %), DATA_ACTIVATION 23 981 (48,18 %), DATA_TRAFIC 49 517 (99,48 %) et DATA_Refill les 49 777 contrats du parc. Les agrégats transversaux ne portent donc pas tous sur la même population.
- Les trois statuts sont observés dans DATA_PARC, mais les dates de changement de statut ne sont pas fournies. Les données mensuelles seules ne permettent pas de dater un départ ni d'établir le sens causal des associations.
- La période disponible est courte (cinq mois); les unités de `VOLUME` et `DUREE_APPEL` ainsi que le sens métier des statuts sont à confirmer.
- DATA_ACTIVATION contient des mois manquants; ils ne sont pas inclus dans les tendances mensuelles.

## Reproduction

Exécuter `notebooks/02_exploration_descriptive.ipynb` depuis la racine du dépôt, avec les dépendances déjà déclarées dans `requirements.txt`. Le notebook affiche les profils, les agrégats mensuels et les effectifs utilisés pour les comparaisons.
