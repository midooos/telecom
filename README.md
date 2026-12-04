# Fidélisation des clients télécoms : analyse et prédiction du churn

Projet de fin de module : **comprendre et prédire le départ des clients (churn)** d'un opérateur télécom à partir de 5 fichiers d'exploitation
(`DATA_PARC`, `DATA_DATA`, `DATA_ACTIVATION`, `DATA_Refill`, `DATA_TRAFIC`, janvier à mai 2026).

Le projet a été réalisé **avec deux méthodes d'ETL** sur les mêmes données :

| | Méthode 1 : code (VS Code) | Méthode 2 : outil graphique (KNIME) |
|---|---|---|
| Idée | Pipeline complet écrit en Python, SQL et dbt | Workflow à blocs, sans code |
| Dossier | `ingestion/`, `infra/`, `snowflake/`, `dbt/`, `airflow/`, `src/`, `notebooks/` | `knime/` |
| Chargement | Scripts Python, CDC Debezium, Kafka, S3 | Lecture directe des fichiers `.txt` |
| Cible | Postgres, puis Snowflake (RAW, CLEANED, BUSINESS) | Postgres |
| Orchestration | Airflow | Exécution du workflow dans KNIME |

## Méthode 1 : pipeline en code (VS Code)

```mermaid
flowchart LR
    F["5 fichiers .txt"] --> L["load_files_to_postgres.py"]
    L --> P[("Postgres source<br/>data_parc, data_data, ...")]
    P --> D["Debezium (CDC)"]
    D --> K["Kafka"]
    K --> C["kafka_to_s3.py"]
    C --> S3[("S3<br/>S3Mock local, AWS S3 pour Snowflake")]
    S3 --> R["Snowflake RAW"]
    R --> SV["dbt silver<br/>Snowflake CLEANED"]
    SV --> G["dbt gold<br/>Snowflake BUSINESS"]
    G --> PBI["Power BI"]
    G --> ML["Python : table d'apprentissage,<br/>modèles, scores"]
    ML --> SC[("SCORES_CHURN")]
    SC --> PBI
    AF["Airflow : load_raw, dbt_silver,<br/>dbt_test, dbt_gold"] -.-> R
```

| Étape | Technologie | Où dans le dépôt |
|---|---|---|
| Base source | PostgreSQL 16 (Docker, port 5433, `wal_level=logical`) | `docker-compose.yml`, `infra/postgres/01_tables.sql` |
| Chargement des fichiers | Python (pandas, psycopg2) | `ingestion/load_files_to_postgres.py` |
| Capture des changements (CDC) | Debezium + Kafka (Docker) | `infra/debezium/telecom-connector.json`, `ingestion/register_connector.py`, `ingestion/simulate_changes.py` |
| Data lake | Consumer Kafka vers S3 (JSON Lines) ; S3Mock en local, vrai bucket AWS pour Snowflake | `ingestion/kafka_to_s3.py`, `docs/AWS_S3_SETUP.md` |
| Entrepôt | Snowflake : schémas `RAW`, `CLEANED`, `BUSINESS`, rôles, resource monitor | `snowflake/*.sql` |
| Transformation | dbt : `silver` (nettoyage) puis `gold` (dimensions, faits, agrégats) | `dbt/models/silver/`, `dbt/models/gold/`, `dbt/macros/` |
| Orchestration | Airflow : `load_raw`, `dbt_silver`, `dbt_test`, `dbt_gold` (tous les jours) | `airflow/dags/telecom_pipeline.py`, `docs/AIRFLOW_SETUP.md` |
| Prédiction du churn | Python, scikit-learn : table d'apprentissage, comparaison de modèles, choix du seuil, scoring | `src/`, `notebooks/`, `docs/CHURN_DEFINITION.md`, `docs/INTERPRETATION_MODELE.md` |
| Restitution | Power BI, projet `.pbip`, table `SCORES_CHURN` | `powerbi/`, `docs/MAQUETTE_DASHBOARD.md` |
| Qualité et CI | pytest, ruff, GitHub Actions (lint, validation compose, `dbt parse`) | `tests/`, `.github/workflows/ci.yml` |

Couches de données du warehouse :

- **RAW** : copie brute des données, tout en texte.
- **CLEANED** (dbt silver) : types corrects, doublons supprimés, dates converties.
- **BUSINESS** (dbt gold) : modèle en étoile et agrégats pour le dashboard, plus la table des scores de churn.

## Méthode 2 : ETL avec KNIME

Le workflow se trouve dans **`knime/etl_telecom.knwf`** (à importer dans KNIME : *File, Import KNIME Workflow*).
Il remplace l'étape de chargement en code : il lit les 5 fichiers, les nettoie et les écrit dans PostgreSQL.

```mermaid
flowchart LR
    F1["DATA_PARC.txt"] --> A["CSV Reader, String to Date&Time,<br/>Row Filter, Duplicate Row Filter"] --> W1["DB Writer : parc"]
    F2["DATA_DATA.txt"] --> B["CSV Reader, String Manipulation, Column Renamer,<br/>String to Date&Time, String to Number,<br/>Duplicate Row Filter"] --> W2["DB Writer : data"]
    F3["DATA_Refill.txt"] --> C["même chaîne que DATA"] --> W3["DB Writer : refill"]
    F4["DATA_TRAFIC.txt"] --> D["même chaîne, sans<br/>Duplicate Row Filter"] --> W4["DB Writer : trafic"]
    F5["DATA_ACTIVATION.txt"] --> E["même chaîne, sans<br/>Duplicate Row Filter"] --> W5["DB Writer : activation"]
    W1 --> PG
    W2 --> PG
    W3 --> PG
    W4 --> PG
    W5 --> PG
    PG[("PostgreSQL, localhost:5433<br/>via un PostgreSQL Connector")]
```

| Élément | Détail |
|---|---|
| Outil | KNIME Analytics Platform (interface à blocs, sans code) |
| Entrées | Les 5 fichiers `.txt`, séparateur `\|` (bloc *CSV Reader*) |
| Nettoyage | Conversion des dates et des nombres, mois ramené à une date, colonnes renommées, doublons supprimés (PARC, DATA, Refill), filtre sur le statut (PARC) |
| Sortie | Tables PostgreSQL `parc`, `data`, `refill`, `trafic`, `activation` (schéma `public`, base du conteneur `source-db`, port 5433) |
| Écriture | Un seul bloc *PostgreSQL Connector* pour les 5 chaînes ; taille de lot 1 000 (10 000 pour `trafic`) |

Pour relancer le workflow :

1. Démarrer Postgres : `docker compose up -d source-db`
2. Importer `knime/etl_telecom.knwf` dans KNIME.
3. Dans chacun des 5 blocs *CSV Reader*, **remplacer le chemin du fichier** par celui de votre PC (le workflow contient des chemins `C:\Users\...` propres à son auteur).
4. Dans le bloc *PostgreSQL Connector*, saisir la base et les identifiants de votre `.env`.
5. Cliquer *Execute all*, puis vérifier les nombres de lignes avec `SELECT COUNT(*)` sur chaque table.

Les tables écrites par KNIME (`parc`, `data`, ...) sont **distinctes** de celles du script Python (`data_parc`, `data_data`, ...) : elles n'alimentent pas le CDC Debezium.

## Suivi du projet (Jira)

Les tâches sont suivies dans Jira, projet **SCRUM** : https://blackhat.atlassian.net/jira/software/projects/SCRUM/boards/1

- Chaque membre (étiquettes `M1` à `M5`) a ses tickets : ingestion, Snowflake, dbt, Airflow, prédiction, Power BI.
- Une branche et une pull request par ticket, relue par un autre membre avant la fusion dans `main`.

## Structure du dépôt

| Dossier | Contenu |
|---|---|
| `.github/`, `.vscode/` | CI GitHub Actions, modèle de pull request, réglages VS Code |
| `airflow/dags/` | DAG d'orchestration |
| `data/` | données locales (non versionnées) |
| `dbt/` | modèles dbt silver et gold, macros |
| `docs/` | profil des données, définition du churn, dictionnaire de données, maquette du dashboard, guides d'installation |
| `infra/` | Postgres, Debezium, image Airflow |
| `ingestion/` | scripts de chargement, CDC, consumer Kafka vers S3 |
| `knime/` | workflow KNIME (méthode 2) |
| `models/` | modèles entraînés (non versionnés) |
| `notebooks/` | exploration des données, table d'apprentissage, modèles |
| `powerbi/` | projet Power BI (`.pbip`) |
| `scripts/`, `src/`, `tests/` | utilitaires, code Python réutilisable, tests |
| `snowflake/` | scripts SQL du warehouse |

## 1. Prérequis

| Outil | Remarque |
|---|---|
| **Python 3.11 ou 3.12** | cocher « Add to PATH » sous Windows (éviter 3.13 : dbt-snowflake peut ne pas être compatible) |
| **VS Code** | accepter les extensions recommandées à l'ouverture du dossier |
| **Docker Desktop** | Windows : activer WSL2 ; allouer **≥ 6 Go de RAM** à Docker |
| **Git** + compte **GitHub** | |
| **Power BI Desktop** | Windows uniquement |
| **Snowflake** (essai 30 jours) | à créer quand vous arrivez à la couche warehouse |
| **AWS** (offre gratuite) | vrai bucket S3 pour Snowflake (Snowflake ne lit pas S3Mock) |

## 2. Installation (chaque membre)

```bash
cp .env.example .env                    # Windows PowerShell : Copy-Item .env.example .env

python -m venv .venv
source .venv/bin/activate               # Windows : .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m ipykernel install --user --name telecom-churn --display-name "Python (telecom-churn)"
```
Puis dans VS Code : **Fichier → Ouvrir le dossier**, **Python: Select Interpreter** → `.venv`, et dans un notebook **Sélectionner le noyau** → *Python (telecom-churn)*.

## 3. Démarrer l'infrastructure

```bash
docker compose up -d                              # Postgres, Kafka, Debezium, S3Mock
docker compose --profile airflow up -d --build    # + Airflow (plus lourd)
docker compose --profile airflow down             # tout arrêter  (down -v : repartir de zéro)
```
Sous Windows sans `make` : **Ctrl+Shift+P → Tasks: Run Task**. Avec `make` : `make up`, `make airflow`, `make ps`, `make down`.

| Service | Adresse | Identifiants |
|---|---|---|
| Postgres (source) | `localhost:5433` | voir `.env` |
| Kafka (depuis votre PC) | `localhost:29092` | — |
| Debezium Connect | http://localhost:8083 | — |
| Kafka UI | http://localhost:8088 | — |
| S3Mock (API S3 locale) | http://localhost:9090 | identifiants AWS de test dans `.env` |
| Airflow | http://localhost:8081 | `admin` / `admin` |

Le bucket S3Mock `telecom-datalake` est créé automatiquement; il n'y a pas de
console Web. Dans le conteneur Debezium, la base s'appelle `source-db:5432`
(et non `localhost:5433`).

## 4. Configuration déjà en place
- **`docker-compose.yml`** : infrastructure ci-dessus, avec consumer Kafka → S3 (service `kafka-to-s3`).
- **`.env.example`** : toutes les variables (Postgres, Kafka, S3, Snowflake). Jamais commité une fois copié en `.env`.
- **`requirements.txt`** : pandas, scikit-learn, Jupyter, dbt-Snowflake, connecteurs Postgres/Kafka/S3/Snowflake.
- **`dbt/dbt_project.yml` + `profiles.yml`** : `models/silver` → schéma `CLEANED`, `models/gold` → schéma `BUSINESS` ; connexion Snowflake lue dans `.env`. La macro `generate_schema_name` (`dbt/macros/`) fait porter aux schémas exactement ces noms.
- **`infra/airflow/Dockerfile`** : Airflow avec dbt installé dans un environnement séparé (`/home/airflow/dbt_venv/bin/dbt`).
- **`.vscode/`** : réglages, extensions recommandées (Python, Jupyter, Docker, dbt, Snowflake, GitLens, Jira), tâches Docker.
- **`.github/`** : CI minimale (lint, validation compose, `dbt parse`) et modèle de pull request.
- **`pyproject.toml`** : réglages `ruff` et `pytest`. **`.gitignore`**, **`.editorconfig`**, **`.gitattributes`** : bonnes pratiques d'équipe.

## 5. Où mettre le code et les données

| Dossier | Contenu à y mettre |
|---|---|
| `data/raw/` | vos fichiers `.txt` d'origine (non versionnés) |
| `data/interim/`, `data/processed/` | données intermédiaires / finales générées (non versionnées) |
| `infra/postgres/` | scripts `.sql` de création des tables sources (exécutés au 1er démarrage du conteneur) |
| `infra/debezium/` | configuration JSON du connecteur Debezium |
| `ingestion/` | scripts d'ingestion (chargement, consumer Kafka → S3, simulation) |
| `snowflake/` | scripts SQL du warehouse (entrepôt, schémas, rôles, stage S3, tables RAW) |
| `dbt/models/silver/` · `dbt/models/gold/` | modèles dbt des couches Cleaned et Business Ready |
| `dbt/macros/` · `dbt/tests/` | macros et tests dbt |
| `airflow/dags/` | DAG Airflow (monté dans le conteneur) |
| `src/` · `notebooks/` · `models/` | code Python réutilisable · notebooks · modèles entraînés (non versionnés) |
| `tests/` | tests Python (`pytest`) |
| `scripts/` | petits utilitaires |
| `powerbi/` | fichier `.pbix` |
| `docs/` | documentation, rapport |

## 6. Dépannage
| Symptôme | Solution |
|---|---|
| `port is already allocated` | un autre programme utilise le port : changer le mapping dans `docker-compose.yml` (la source utilise 5433 pour éviter un Postgres local) |
| Conteneurs lents ou qui redémarrent | Docker Desktop → Settings → Resources : ≥ 6 Go ; ne pas lancer Airflow si le PC est juste |
| `Activate.ps1` bloqué (Windows) | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `pip install` échoue (dbt + ML ensemble) | créer un second venv `.venv-dbt` avec seulement `dbt-snowflake` |
| Snowflake `account not found` | `SNOWFLAKE_ACCOUNT` = `xy12345.eu-west-1` ou `org-compte`, **sans** `https://` ni `.snowflakecomputing.com` |

## 7. Statut
Vérifié : syntaxe de `docker-compose.yml` (profil Airflow inclus) et des fichiers de configuration. **Non vérifié** : le démarrage réel des conteneurs et la connexion à Snowflake, à tester par chacun à la première utilisation.
