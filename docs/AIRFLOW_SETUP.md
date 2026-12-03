# Démarrer Airflow

Créez `.env` à partir de `.env.example`, puis démarrez Docker Desktop et lancez
les services Airflow avec :

```powershell
docker compose --profile airflow up -d --build
```

L'interface est disponible à `http://localhost:8081`. Pour l'environnement de
développement, le compte initial est `admin` / `admin`.

## Notifications SMTP

Définissez `ALERT_EMAIL` dans `.env` pour activer les e-mails d'échec du DAG.
Configurez ensuite `AIRFLOW__SMTP__SMTP_HOST`, `AIRFLOW__SMTP__SMTP_PORT`,
`AIRFLOW__SMTP__SMTP_USER`, `AIRFLOW__SMTP__SMTP_PASSWORD`,
`AIRFLOW__SMTP__SMTP_MAIL_FROM` et `AIRFLOW__SMTP__SMTP_STARTTLS` dans `.env`.
Pour SSL implicite, utilisez `AIRFLOW__SMTP__SMTP_SSL`; ne partagez ni ne
commitez le mot de passe SMTP. Recréez les services avec `docker compose
--profile airflow up -d` pour appliquer la configuration.
