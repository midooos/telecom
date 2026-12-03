# Consumer Kafka vers S3

Le consumer lit les topics Debezium `telecom.public.data_parc`,
`telecom.public.data_data`, `telecom.public.data_activation`,
`telecom.public.data_refill` et `telecom.public.data_trafic`.

Chaque lot produit un objet JSON Lines UTF-8 dans un dossier par table :

```text
<table>/AAAA/MM/JJ/partition-<partition>/<premier-offset>-<dernier-offset>-<empreinte>.jsonl
```

Chaque ligne conserve l'enveloppe Debezium, notamment `payload.before`,
`payload.after`, `payload.op` et `payload.ts_ms`. Les messages tombstone sans
valeur sont ignorés. Les offsets sont validés après l'écriture du lot dans S3.
Le consumer réessaie les erreurs S3 avec un délai exponentiel, puis s'arrête en
erreur si les écritures échouent encore. Les messages non validés sont relus au
redémarrage (livraison au moins une fois) ; une panne après certaines écritures
S3 peut donc laisser des objets dupliqués. En aval, les tables d'événements
utilisent leur identifiant source avec `_TS_MS` et `_OP`; PARC est dédoublonné
par `CONTRAT_CLIENT`.

Pour S3Mock via Docker Compose, le service utilise `http://s3mock:9090`.
Depuis l'hôte, `S3_ENDPOINT_URL` est `http://localhost:9090`. Les identifiants
AWS de test viennent de `.env`; Snowflake doit utiliser un véritable bucket AWS.

Après avoir démarré Kafka, S3Mock et Debezium, le consumer démarre avec
`docker compose up -d`.

```powershell
docker compose up -d --build kafka-to-s3
```

Pour un lancement local, activez l'environnement Python du projet puis exécutez
`python ingestion/kafka_to_s3.py`. Le fichier `.env` fournit les variables de
connexion.

## Démontrer les changements CDC

Après avoir démarré Postgres, Debezium, Kafka, S3Mock et le consumer,
exécutez :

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

Listez les objets du bucket avec l'AWS CLI pointée sur
`http://localhost:9090`, puis recherchez le préfixe
`data_parc/AAAA/MM/JJ/` et `SIMULATION-demo01-` dans les lignes JSON. Les
opérations Debezium attendues sont
`c` (création), `u` (suspension) et `d` (suppression); pour une suppression,
l'identifiant se trouve dans `payload.before.CONTRAT_CLIENT`. Vérifiez les
objets avant le nettoyage : celui-ci émet lui aussi des événements de suppression
pour les contrats synthétiques encore présents.
