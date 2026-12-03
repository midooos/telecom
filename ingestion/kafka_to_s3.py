"""Transfère les événements Debezium de Kafka vers S3 par lots."""

import hashlib
import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from confluent_kafka import Consumer, KafkaError
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
BATCH_SIZE = 1_000
FLUSH_INTERVAL_SECONDS = 30
MAX_S3_ATTEMPTS = 5
INITIAL_RETRY_DELAY_SECONDS = 1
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
    """Configure un endpoint S3 local ou AWS depuis l'environnement."""
    endpoint = os.getenv("S3_ENDPOINT_URL", "").strip()
    options = {
        "region_name": os.getenv("AWS_DEFAULT_REGION", "eu-west-1"),
    }
    if endpoint:
        options["endpoint_url"] = endpoint
        options["config"] = Config(s3={"addressing_style": "path"})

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
    for (table, partition), records in batch.items():
        if not records:
            continue
        body = (
            "\n".join(record for _, record in records) + "\n"
        ).encode("utf-8")
        offsets = ",".join(str(offset) for offset, _ in records)
        batch_id = hashlib.sha256(offsets.encode("ascii")).hexdigest()[:16]
        first_offset, last_offset = records[0][0], records[-1][0]
        key = (
            f"{table}/{date_path}/partition-{partition}/"
            f"{first_offset}-{last_offset}-{batch_id}.jsonl"
        )
        for attempt in range(MAX_S3_ATTEMPTS):
            try:
                s3_client.put_object(
                    Bucket=bucket,
                    Key=key,
                    Body=body,
                    ContentType="application/x-ndjson",
                )
                LOGGER.info(
                    "%s : %s événements écrits dans %s",
                    table,
                    len(records),
                    key,
                )
                break
            except (BotoCoreError, ClientError):
                if attempt + 1 == MAX_S3_ATTEMPTS:
                    LOGGER.exception(
                        "Échec S3 après %s tentatives pour %s",
                        MAX_S3_ATTEMPTS,
                        key,
                    )
                    raise
                delay = INITIAL_RETRY_DELAY_SECONDS * (2**attempt)
                LOGGER.exception(
                    "Échec S3 pour %s (tentative %s/%s); nouvel essai dans %s s",
                    key,
                    attempt + 1,
                    MAX_S3_ATTEMPTS,
                    delay,
                )
                time.sleep(delay)

    committed = consumer.commit(asynchronous=False)
    failures = [partition for partition in committed or [] if partition.error]
    if failures:
        raise RuntimeError(f"Échec du commit Kafka : {failures}")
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
    batch = {(table, 0): [] for table in TABLES}
    message_count = 0
    last_flush = time.monotonic()
    missing_topics = set()
    consumer.subscribe(list(TOPIC_TO_TABLE))

    try:
        s3_client = create_s3_client()
        while True:
            message = consumer.poll(1.0)
            if message is not None:
                if message.error():
                    if message.error().code() == KafkaError.UNKNOWN_TOPIC_OR_PART:
                        error = str(message.error())
                        if error not in missing_topics:
                            LOGGER.warning(
                                "Topic Kafka absent temporairement; attente de Debezium : %s",
                                error,
                            )
                            missing_topics.add(error)
                    else:
                        raise RuntimeError(f"Erreur Kafka : {message.error()}")
                else:
                    table = TOPIC_TO_TABLE.get(message.topic())
                    if table is None:
                        raise ValueError(
                            f"Topic Kafka inattendu : {message.topic()}"
                        )

                    message_count += 1
                    value = message.value()
                    if value is not None:
                        record = json.loads(value)
                        encoded = json.dumps(
                            record, ensure_ascii=False, separators=(",", ":")
                        )
                        key = (table, message.partition())
                        batch.setdefault(key, []).append(
                            (message.offset(), encoded)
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
    except Exception:
        LOGGER.exception("Arrêt du consumer après une erreur; les offsets non validés seront relus")
        raise
    finally:
        consumer.close()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    main()
