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
