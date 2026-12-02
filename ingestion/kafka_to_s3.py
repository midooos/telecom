"""Transfère les événements Debezium de Kafka vers S3 par lots."""

import json
import logging
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import boto3
from confluent_kafka import Consumer
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
BATCH_SIZE = 1_000
FLUSH_INTERVAL_SECONDS = 30
TOPIC_PREFIX = "telecom"
TABLES = (
    "data_parc",
    "data_data",
    "data_activation",
    "data_refill",
    "data_trafic",
)
TOPIC_TO_TABLE = {
    f"{TOPIC_PREFIX}.public.{table}": table for table in TABLES
}
LOGGER = logging.getLogger(__name__)


def create_s3_client():
    """Configure S3 ou MinIO depuis les variables d'environnement."""
    endpoint = os.getenv("S3_ENDPOINT_URL", "").strip()
    options = {
        "region_name": os.getenv("AWS_DEFAULT_REGION", "eu-west-1"),
    }
    if endpoint:
        options["endpoint_url"] = endpoint

    access_key = os.getenv("AWS_ACCESS_KEY_ID", "").strip()
    secret_key = os.getenv("AWS_SECRET_ACCESS_KEY", "").strip()
    if bool(access_key) != bool(secret_key):
        raise RuntimeError("AWS_ACCESS_KEY_ID et AWS_SECRET_ACCESS_KEY doivent être définies ensemble")
    if access_key:
        options["aws_access_key_id"] = access_key
        options["aws_secret_access_key"] = secret_key

    return boto3.client("s3", **options)


def flush_batch(consumer, s3_client, bucket, batch, message_count):
    """Écrit les objets JSON puis valide les offsets Kafka."""
    if message_count == 0:
        return 0

    now = datetime.now(timezone.utc)
    date_path = now.strftime("%Y/%m/%d")
    batch_id = uuid.uuid4().hex
    for table, records in batch.items():
        if not records:
            continue
        body = ("\n".join(records) + "\n").encode("utf-8")
        key = f"{table}/{date_path}/{now:%H%M%S%f}-{batch_id}.jsonl"
        s3_client.put_object(
            Bucket=bucket,
            Key=key,
            Body=body,
            ContentType="application/x-ndjson",
        )
        LOGGER.info("%s : %s événements écrits dans %s", table, len(records), key)

    consumer.commit(asynchronous=False)
    for records in batch.values():
        records.clear()
    return 0


def main():
    """Consomme les cinq topics et écrit un fichier par table et par lot."""
    load_dotenv(ROOT / ".env")
    bootstrap = os.getenv("KAFKA_BOOTSTRAP", "").strip()
    bucket = os.getenv("S3_BUCKET", "").strip()
    if not bootstrap or not bucket:
        raise RuntimeError("KAFKA_BOOTSTRAP et S3_BUCKET doivent être définies")

    consumer = Consumer(
        {
            "bootstrap.servers": bootstrap,
            "group.id": "telecom-s3-consumer",
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
        }
    )
    s3_client = create_s3_client()
    batch = {table: [] for table in TABLES}
    message_count = 0
    last_flush = time.monotonic()
    consumer.subscribe(list(TOPIC_TO_TABLE))

    try:
        while True:
            message = consumer.poll(1.0)
            if message is not None:
                if message.error():
                    raise RuntimeError(f"Erreur Kafka : {message.error()}")

                table = TOPIC_TO_TABLE.get(message.topic())
                if table is None:
                    raise ValueError(f"Topic Kafka inattendu : {message.topic()}")

                message_count += 1
                value = message.value()
                if value is not None:
                    record = json.loads(value)
                    batch[table].append(
                        json.dumps(record, ensure_ascii=False, separators=(",", ":"))
                    )

                if message_count >= BATCH_SIZE:
                    message_count = flush_batch(
                        consumer, s3_client, bucket, batch, message_count
                    )
                    last_flush = time.monotonic()

            if message_count and time.monotonic() - last_flush >= FLUSH_INTERVAL_SECONDS:
                message_count = flush_batch(
                    consumer, s3_client, bucket, batch, message_count
                )
                last_flush = time.monotonic()
    finally:
        consumer.close()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    main()
