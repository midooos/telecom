# Configuration du bucket AWS S3 pour Snowflake

1. Dans la console AWS S3, créez un bucket dans la région souhaitée. Remplacez
   `À REMPLACER` dans les exemples SQL par son nom, puis exécutez
   `snowflake/02_s3_stage.sql` dans Snowflake avec un rôle autorisé à créer une
   intégration, un format de fichier et un stage.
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

3. Créez un rôle IAM dédié à Snowflake et attachez-lui cette policy. Le rôle doit
   utiliser la relation de confiance AWS que vous mettrez à jour à l'étape 5.
4. Exécutez `DESC INTEGRATION TELECOM_S3_INTEGRATION;` dans Snowflake. Relevez
   `STORAGE_AWS_IAM_USER_ARN` et `STORAGE_AWS_EXTERNAL_ID` dans le résultat.
5. Dans IAM, modifiez la trust policy du rôle : utilisez
   `STORAGE_AWS_IAM_USER_ARN` comme `Principal.AWS` et ajoutez
   `STORAGE_AWS_EXTERNAL_ID` dans `Condition.StringEquals.sts:ExternalId`.
6. Dans Snowflake, remplacez l'ARN du rôle IAM et le nom du bucket dans
   `snowflake/02_s3_stage.sql`, puis relancez le script et vérifiez le stage avec
   `LIST @TELECOM_CHURN.RAW.STG_TELECOM;`.
