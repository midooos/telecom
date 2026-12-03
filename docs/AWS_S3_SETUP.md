# Configuration du bucket AWS S3 pour Snowflake

1. Dans la console AWS S3, créez un bucket dans la région souhaitée.
2. Dans IAM, créez une policy pour le bucket. Remplacez les deux ARN avec le nom
   réel du bucket :

   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Action": ["s3:ListBucket"],
         "Resource": "arn:aws:s3:::À REMPLACER"
       },
       {
         "Effect": "Allow",
         "Action": ["s3:GetObject", "s3:GetObjectVersion"],
         "Resource": "arn:aws:s3:::À REMPLACER/*"
       }
     ]
   }
   ```

3. Créez un rôle IAM dédié à Snowflake et attachez-lui cette policy. Gardez son
   ARN; vous le renseignerez dans le script Snowflake à l'étape suivante.
4. Remplacez `À REMPLACER` par le bucket et l'ARN du rôle IAM dans
   `snowflake/02_s3_stage.sql`, puis exécutez-le dans Snowflake avec un rôle
   autorisé à créer une intégration, un format de fichier et un stage.
5. Exécutez `DESC INTEGRATION TELECOM_S3_INTEGRATION;` dans Snowflake. Relevez
   `STORAGE_AWS_IAM_USER_ARN` et `STORAGE_AWS_EXTERNAL_ID` dans le résultat.
6. Dans IAM, modifiez la trust policy du rôle : utilisez
   `STORAGE_AWS_IAM_USER_ARN` comme `Principal.AWS` et ajoutez
   `STORAGE_AWS_EXTERNAL_ID` dans `Condition.StringEquals.sts:ExternalId`.
7. Vérifiez le stage avec `LIST @TELECOM_CHURN.RAW.STG_TELECOM;`.
