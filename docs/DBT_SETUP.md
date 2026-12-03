# Configuration et vérification dbt

`dbt/profiles.yml` lit `SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_USER` et
`SNOWFLAKE_PASSWORD` depuis l'environnement. Pour permettre `dbt parse` dans
VS Code sans compte configuré, les variables absentes prennent la valeur
`dummy`; ce n'est pas un accès Snowflake utilisable. `dbt debug` exige les
identifiants réels. `SNOWFLAKE_ROLE`,
`SNOWFLAKE_WAREHOUSE` et `SNOWFLAKE_DATABASE` sont facultatives et ont les
valeurs de développement indiquées dans `.env.example`.

Les fichiers YAML utilisent la syntaxe `arguments` des tests génériques de dbt
1.10; installez la version `dbt-snowflake>=1.10,<1.11` indiquée dans le projet.

Depuis la racine du dépôt, après avoir rempli `.env` avec les accès Snowflake :

```powershell
.\.venv\Scripts\Activate.ps1
dbt debug --project-dir dbt --profiles-dir dbt
```

Sans activation du venv :

```powershell
.\.venv\Scripts\dbt.exe debug --project-dir dbt --profiles-dir dbt
```

`dbt debug` vérifie le profil et tente la connexion ; il nécessite un compte
Snowflake accessible et les identifiants réels dans `.env`. Ne partagez pas sa
sortie si elle contient des informations de compte.

La CI valide la compilation sans connexion à Snowflake :

```powershell
$env:SNOWFLAKE_ACCOUNT = "dummy"
$env:SNOWFLAKE_USER = "dummy"
$env:SNOWFLAKE_PASSWORD = "dummy"
dbt parse --project-dir dbt --profiles-dir dbt
```

La macro `generate_schema_name` envoie `silver` vers `CLEANED` et `gold` vers
`BUSINESS`, sans préfixer les schémas avec le schéma par défaut du profil.
