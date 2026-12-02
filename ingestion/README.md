# Consumer Kafka vers S3

Le consumer lit les topics Debezium `telecom.public.data_parc`,
`telecom.public.data_data`, `telecom.public.data_activation`,
`telecom.public.data_refill` et `telecom.public.data_trafic`.

Chaque lot produit un objet JSON Lines UTF-8 dans un dossier par table :

```text
<table>/AAAA/MM/JJ/<heure>-<identifiant>.jsonl
```

Chaque ligne conserve l'enveloppe Debezium, notamment `payload.before`,
`payload.after`, `payload.op` et `payload.ts_ms`. Les messages tombstone sans
valeur sont ignorés. Les offsets sont validés après l'écriture du lot dans S3.

Pour MinIO via Docker Compose, le service utilise `http://minio:9000` et les
variables `S3_BUCKET`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` et
`AWS_DEFAULT_REGION` de `.env`. Depuis l'hôte, `S3_ENDPOINT_URL` est normalement
`http://localhost:9000`.

Après avoir démarré Kafka, MinIO et Debezium, démarrez le consumer avec :

```powershell
docker compose up -d --build kafka-to-s3
```

Pour un lancement local, activez l'environnement Python du projet puis exécutez
`python ingestion/kafka_to_s3.py`. Le fichier `.env` fournit les variables de
connexion.

## Démontrer les changements CDC

Après avoir démarré Postgres, Debezium, Kafka, MinIO et le consumer, exécutez :

```powershell
python ingestion/simulate_changes.py --run-id demo01
```

Le script insère trois contrats synthétiques, suspend l'un d'eux (`A` vers `S`)
et supprime le troisième dans une transaction. Il affiche leurs identifiants
après validation. Les données synthétiques restantes sont supprimables après
vérification des fichiers S3 :

```powershell
python ingestion/simulate_changes.py --cleanup demo01
```

Dans MinIO, ouvrez le préfixe `data_parc/AAAA/MM/JJ/` et recherchez
`SIMULATION-demo01-` dans les lignes JSON. Les opérations Debezium attendues sont
`c` (création), `u` (suspension) et `d` (suppression); pour une suppression,
l'identifiant se trouve dans `payload.before.CONTRAT_CLIENT`. Vérifiez les
objets avant le nettoyage : celui-ci émet lui aussi des événements de suppression
pour les contrats synthétiques encore présents.
