# Anomalies et décisions de préparation

Les contrôles ci-dessous proviennent des profils des fichiers de janvier à mai
2026. Les valeurs sont conservées sans correction ni suppression silencieuse.

## PARC

- 2 917 dates d'activation sont au format `jj/mm/aaaa` sans heure; 46 860
  comportent une heure. Les deux formats sont convertis; minuit ne représente
  pas une heure réellement connue pour les dates sans heure.
- Les segments ont plusieurs libellés, dont `Enterprise/SME` et
  `Entreprise/Soho`. Ils restent tels quels jusqu'à validation d'une règle de
  regroupement métier.

## DATA

- `TYPE_TRAFIC` vaut `34` sur les 151 981 lignes; les unités de `VOLUME` sont
  inconnues. Le code et la valeur source sont préservés.
- 564 contrats distincts ne figurent pas dans le snapshot PARC. Les faits sont
  préservés et le test de relation signale ces références en avertissement.

## ACTIVATION

- 2 lignes n'ont pas de mois, 16 296 coûts sont vides et une ligne est
  entièrement dupliquée. Le mois manquant devient `NULL`, le coût reste `NULL`;
  les événements CDC sont dédupliqués par identifiant source.
- 2 contrats distincts ne figurent pas dans PARC. Les faits sont préservés et
  le test de relation signale ces références en avertissement.

## REFILL

- 11 432 bonus sont négatifs, 55 412 valent zéro et 2 434 dépassent 5 000;
  2 330 de ces derniers concernent `Recharge electronique Data`. Les montants
  restent inchangés jusqu'à validation de l'hypothèse d'unités différentes.
- 223 contrats distincts ne figurent pas dans le snapshot PARC. Les faits sont
  préservés et le test de relation signale ces références en avertissement.

## TRAFIC

- 124 155 durées sont vides; la durée manque souvent pour les SMS. Elles sont
  converties en `NULL`, sans valeur de remplacement.
- 2 contrats distincts ne figurent pas dans PARC. Les faits sont préservés et
  le test de relation signale ces références en avertissement.

## CDC et typage des dates

- Une reprise après une écriture S3 partielle peut relire des événements déjà
  écrits. Le consumer fournit une livraison au moins une fois; les objets sont
  partitionnés par table et partition.
- Postgres transmet les dates et horodatages à Debezium sous forme typée. Le
  connecteur peut les sérialiser comme jours depuis l'époque ou comme
  millisecondes/microsecondes. Les macros silver acceptent ces formats et les
  formats textuels des fichiers sources.
- Les décimaux sont configurés en chaînes afin qu'ils restent lisibles dans les
  enveloppes JSON et convertibles dans dbt.

Les tests `relationships` silver signalent les contrats sans entrée PARC en
avertissement (DATA : 564, ACTIVATION : 2, REFILL : 223, TRAFIC : 2). Ils ne
bloquent pas le DAG; les autres tests de qualité restent bloquants.
