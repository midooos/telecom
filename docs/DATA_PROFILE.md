# Profil des données

## DATA_TRAFIC_M05.txt

- Séparateur : `|`
- Dimensions : 1 402 586 lignes et 10 colonnes
- Période couverte : janvier à mai 2026 (`MOIS_YEAR`, format `mm/aaaa`)
  - 01/2026 : 280 837 lignes
  - 02/2026 : 285 024 lignes
  - 03/2026 : 276 601 lignes
  - 04/2026 : 271 669 lignes
  - 05/2026 : 288 455 lignes
- Colonnes : `MOIS_YEAR`, `CONTRAT_CLIENT`, `OFFRE`, `CODE_TYPE_TRAFIC`, `TAXATION`, `RESEAU_APPEL`, `DES_DESTINATION_TRAFIC`, `NBR_APPEL`, `DUREE_APPEL`, `COUT_TTC`
- Types de trafic :
  - `VOIX` : 1 278 161 lignes
  - `SMS` : 124 409 lignes
  - `FAX` : 16 lignes
- Contrats distincts (`CONTRAT_CLIENT`) : 49 519
- Valeurs manquantes : 124 155 dans `DUREE_APPEL`; aucune dans les 9 autres colonnes
- Doublons de lignes : 0
- Statistiques numériques (conversion avec `pandas.to_numeric`) :

| Colonne | Moyenne | Minimum | Médiane | Maximum |
|---|---:|---:|---:|---:|
| `NBR_APPEL` | 27,63 | 1 | 7 | 4 513 |
| `DUREE_APPEL` | 2 006,66 | 0 | 358 | 366 176 |
| `COUT_TTC` | 13,75 | 0 | 1,44 | 2 633,16 |

- Valeurs extrêmes : les maximums observés sont élevés par rapport aux médianes; ils sont à vérifier métier avant de les qualifier d'anomalies.
- Anomalies : le notebook ne vérifie pas les formats d'identifiants ni la répartition des valeurs manquantes par type de trafic.

## DATA_PARC_M05.txt

- Séparateur : `|`
- Dimensions : 49 777 lignes et 5 colonnes
- Colonnes : `CONTRAT_CLIENT`, `OFFRE_COMMERCIAL`, `DESC_SEGMENT_CLIENT`, `DATE_ACTIVATION`, `STATUT`
- Période des activations : du 01/01/2006 au 17/02/2016 14:19:53. Le fichier ne contient pas de colonne de mois.
- Valeurs manquantes : aucune dans les 5 colonnes
- Doublons de lignes : 0; contrats distincts : 49 777; lignes avec un contrat répété : 0
- Répartition de `STATUT` :
  - `A` : 47 570
  - `S` : 2 021
  - `D` : 186
- Répartition de `DESC_SEGMENT_CLIENT` :
  - `Residentiels` : 40 496
  - `Elissa` : 3 827
  - `Enterprise/SME` : 3 078
  - `Entreprise/Soho` : 1 057
  - `Enterprise/KeyAccounts` : 762
  - `B2B2C adherent` : 292
  - `B2B2C amicale` : 253
  - `Enterprise/Government` : 12
- Formats de `DATE_ACTIVATION` : 46 860 valeurs au format `jj/mm/aaaa hh:mi:ss` et 2 917 au format `jj/mm/aaaa` sans heure. Les deux formats se convertissent sans échec en date; l'heure des dates sans heure est inconnue.
- Extrêmes de `DATE_ACTIVATION` : 01/01/2006 (date seule) et 17/02/2016 14:19:53.
- Questions pour l'encadrante :
  1. Faut-il conserver les 2 917 activations sans heure en date seule, ou leur attribuer une heure conventionnelle lors de la transformation ?
  2. Quels libellés de segment doivent être regroupés ou normalisés, notamment `Enterprise/SME` et `Entreprise/Soho` ?
  3. Quelle est la signification métier de `S` et `D`, et faut-il inclure ces contrats dans la table client analytique ?

## DATA_DATA_M05.txt

- Séparateur : `|`
- Dimensions : 151 981 lignes et 9 colonnes
- Colonnes : `MOIS_YEAR`, `CONTRAT_CLIENT`, `OFFRE`, `TYPE_TRAFIC`, `TAXATION`, `RESEAU_APPEL`, `NBRE`, `VOLUME`, `COUT_TOTAL`
- Période couverte (`MOIS_YEAR`, format `mm/aaaa`) : janvier à mai 2026
  - 01/2026 : 30 646 lignes
  - 02/2026 : 29 388 lignes
  - 03/2026 : 31 667 lignes
  - 04/2026 : 28 801 lignes
  - 05/2026 : 31 479 lignes
- Contrats distincts (`CONTRAT_CLIENT`) : 23 494
- Valeurs manquantes : aucune dans les 9 colonnes
- Doublons de lignes : 0
- `TYPE_TRAFIC` : la valeur `34` apparaît sur les 151 981 lignes.
- Les colonnes `NBRE`, `VOLUME` et `COUT_TOTAL` se convertissent en numérique sans erreur.
- Statistiques numériques :

| Colonne | Somme | Moyenne | Minimum | Médiane | Maximum |
|---|---:|---:|---:|---:|---:|
| `NBRE` | 5 474 618 | 36,02 | 1 | 26 | 221 |
| `VOLUME` | 531 003 662 624 | 3 493 881,88 | 0 | 6 443 | 443 257 721 |
| `COUT_TOTAL` | 267 705 257,963 | 1 761,44 | 0 | 0,75 | 221 662,8 |

- Valeurs extrêmes : les maximums de `VOLUME` et `COUT_TOTAL` sont élevés par rapport aux médianes et sont à valider métier. L'unité de `VOLUME` n'est pas indiquée dans le fichier.

## DATA_ACTIVATION_M05.txt

- Séparateur : `|`
- Dimensions : 175 236 lignes et 8 colonnes
- Colonnes : `MOIS_YEAR`, `CONTRAT_CLIENT`, `OFFRE`, `CODE_USSD_SERVICE`, `USSD_SERVICE`, `USSD_SERVICE_OPTION`, `NBR_ACTIVATION`, `COUT_TTC`
- Période couverte (`MOIS_YEAR`, format `mm/aaaa`) : janvier à mai 2026; 2 lignes n'ont pas de mois.
  - 01/2026 : 34 800 lignes
  - 02/2026 : 32 577 lignes
  - 03/2026 : 36 466 lignes
  - 04/2026 : 33 998 lignes
  - 05/2026 : 37 393 lignes
- Contrats distincts (`CONTRAT_CLIENT`) : 23 983
- Doublons de lignes : 1
- Valeurs manquantes :
  - `MOIS_YEAR` : 2
  - `CONTRAT_CLIENT` : 0
  - `OFFRE` : 0
  - `CODE_USSD_SERVICE` : 2
  - `USSD_SERVICE` : 17 212
  - `USSD_SERVICE_OPTION` : 17 212
  - `NBR_ACTIVATION` : 4
  - `COUT_TTC` : 16 296
- Les valeurs non vides de `MOIS_YEAR` respectent `mm/aaaa` et se convertissent sans erreur.
- Cardinalité et valeurs les plus fréquentes :
  - `OFFRE` : 55 valeurs distinctes; `PRE - TT 1500%` (52 819), `PRE - 900 bonus` (25 012), `PRE - TT 1000%` (15 372).
  - `CODE_USSD_SERVICE` : 21 codes non vides; `140` (121 183), `106` (22 573), `240` (12 637).
  - `USSD_SERVICE` : 20 libellés non vides; `Forfait Internet Mobile` (103 989), `Option jour` (22 573), `Transfert Forfait Internet Mobile` (12 637).
  - `USSD_SERVICE_OPTION` : 176 libellés non vides; `Activation Forfait Internet Mobile 220 Mo/1j` (25 427), `Activation Forfait Internet Mobile 100 Mo/1j` (16 011), `Transfert Forfait Internet Mobile` (12 637).
- `NBR_ACTIVATION` et `COUT_TTC` se convertissent en numérique sans erreur sur les valeurs non vides.

| Colonne | Valeurs non vides | Somme | Moyenne | Minimum | Médiane | Maximum |
|---|---:|---:|---:|---:|---:|---:|
| `NBR_ACTIVATION` | 175 232 | 650 988 | 3,72 | 1 | 2 | 629 |
| `COUT_TTC` | 158 940 | 1 030 051,667 | 6,48 | 0 | 3 | 600 |

- Valeurs extrêmes : `NBR_ACTIVATION` atteint 629 (médiane 2) et `COUT_TTC` atteint 600 (médiane 3); elles sont à vérifier métier, sans être qualifiées d'anomalies.

## DATA_Refill_M05.txt

- Séparateur : `|`
- Dimensions : 247 977 lignes et 7 colonnes
- Colonnes : `MOIS_YEAR`, `CONTRAT_CLIENT`, `OFFRE_COMMERCIAL`, `TYPE_RECHARGE`, `NBR_RECHARGE`, `MONTANT_RECHARGE`, `MONTANT_BONUS_RECHARGE`
- Période couverte (`MOIS_YEAR`, format `mm/aaaa`) : janvier à mai 2026
  - 01/2026 : 48 332 lignes
  - 02/2026 : 47 701 lignes
  - 03/2026 : 48 657 lignes
  - 04/2026 : 47 966 lignes
  - 05/2026 : 55 321 lignes
- Contrats distincts : 50 000 au total; par mois : 43 482, 43 365, 43 728, 43 019 et 50 000, de janvier à mai respectivement.
- Valeurs manquantes : aucune dans les 7 colonnes
- Doublons de lignes : 0; doublons sur la clé `CONTRAT_CLIENT`, `MOIS_YEAR`, `OFFRE_COMMERCIAL`, `TYPE_RECHARGE` : 0
- Cardinalités : 67 offres distinctes et 5 types de recharge
  - `Recharge Scratch` : 214 270
  - `Injection de solde` : 14 107
  - `Recharge electronique` : 12 869
  - `Recharge eVoucher` : 3 461
  - `Recharge electronique Data` : 3 270
- Statistiques numériques :

| Colonne | Somme | Moyenne | Minimum | Médiane | Maximum |
|---|---:|---:|---:|---:|---:|
| `NBR_RECHARGE` | 2 780 119 | 11,21 | 1 | 6 | 438 |
| `MONTANT_RECHARGE` | 3 262 335,359 | 13,16 | 0 | 10 | 1 118 |
| `MONTANT_BONUS_RECHARGE` | 66 612 614,945 | 268,62 | -245 | 53,7 | 78 643,2 |

- Contrôles métier : 11 432 bonus négatifs, 2 434 bonus supérieurs à 5 000 et 718 recharges de montant nul. À clarifier avec l'équipe métier avant de les traiter comme anomalies.
