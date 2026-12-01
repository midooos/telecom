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

## DATA_Refill_M05.txt

### Vue d'ensemble
- **Volumétrie** : 247 977 lignes × 7 colonnes (15,6 Mo), 50 000 clients distincts (`CONTRAT_CLIENT`)
- **Format** : séparateur `|`, 1ʳᵉ ligne = en-tête, encodage UTF-8 avec BOM, fins de ligne Windows (CRLF)
- **Période couverte** : 01/2026 à 05/2026 (5 mois)
- **Granularité** : une ligne par client × mois × offre × type de recharge (combinaison unique sur toutes les lignes). Un client a donc plusieurs lignes par mois (223 594 couples client × mois pour 247 977 lignes).
- **Clé de jointure** : `CONTRAT_CLIENT`, au format `CC_` + 8 chiffres (242 247 lignes) ou 7 chiffres (5 730 lignes). À confirmer dans les autres fichiers (même format, même longueur).

### Colonnes
| Colonne | Type | Distincts | Contenu |
|---|---|---|---|
| MOIS_YEAR | texte `MM/AAAA` | 5 | mois de la recharge (pas de jour) |
| CONTRAT_CLIENT | texte | 50 000 | identifiant client |
| OFFRE_COMMERCIAL | texte | 67 | offre ; 241 880 lignes commencent par `PRE -`, les 17 autres offres (6 097 lignes) sont des offres Corporate, Forfait, OPTICA… |
| TYPE_RECHARGE | texte | 5 | Recharge Scratch (214 270), Injection de solde (14 107), Recharge electronique (12 869), Recharge eVoucher (3 461), Recharge electronique Data (3 270) |
| NBR_RECHARGE | entier | 201 | min 1 · médiane 6 · max 438 |
| MONTANT_RECHARGE | décimal (point) | 924 | min 0 · médiane 10 · max 1 118 |
| MONTANT_BONUS_RECHARGE | décimal (point) | 8 798 | min -245 · médiane 53,7 · max 78 643,2 |

### Formats de date
Une seule colonne temporelle, `MOIS_YEAR`, en texte `MM/AAAA`. Il n'y a pas de date au jour près. À convertir en date (1er du mois) pour les calculs.

### Valeurs manquantes
Aucune : 0 cellule vide ou « NULL » sur les 7 colonnes.

### Doublons
- 0 ligne entièrement identique.
- Clé client × mois × offre × type unique.
- 116 lignes partagent le même client, mois et type avec une offre différente (263 clients ont plus d'une offre dans le fichier).

### Valeurs extrêmes
- `NBR_RECHARGE` : max 438 pour un 99ᵉ percentile de 71.
- `MONTANT_RECHARGE` : max 1 118 pour un 99ᵉ percentile de 71 ; 718 lignes à 0 alors que `NBR_RECHARGE` ≥ 1.
- `MONTANT_BONUS_RECHARGE` : 11 432 valeurs négatives (4,6 %, jusqu'à -245), 55 412 valeurs à 0 (22,3 %), 2 434 valeurs au-dessus de 5 000, dont 96 % pour « Recharge electronique Data ». Un client a la valeur maximale (78 643,2) à l'identique sur plusieurs mois.

### Couverture par mois
| Mois | Lignes | Clients |
|---|---|---|
| 01/2026 | 48 332 | 43 482 |
| 02/2026 | 47 701 | 43 365 |
| 03/2026 | 48 657 | 43 728 |
| 04/2026 | 47 966 | 43 019 |
| 05/2026 | 55 321 | 50 000 |

36 436 clients apparaissent les 5 mois, 1 137 un seul mois.

### Points d'attention
- Les 50 000 clients sont tous présents en 05/2026 : les clients partis avant mai n'apparaissent pas.
- Le bonus des recharges Data semble exprimé dans une autre unité (hypothèse, à confirmer).
- Fichier à agréger au niveau client avant de construire la table d'apprentissage.