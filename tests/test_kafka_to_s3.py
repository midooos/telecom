"""Tests ciblés du dépôt S3 et du commit Kafka."""

import json

import pytest
from botocore.exceptions import ClientError

from ingestion import kafka_to_s3


class FakeS3:
    def __init__(self, fail_once=False):
        self.fail_once = fail_once
        self.uploads = []

    def put_object(self, **kwargs):
        self.uploads.append(kwargs)
        if self.fail_once:
            self.fail_once = False
            raise ClientError(
                {"Error": {"Code": "SlowDown", "Message": "retry"}},
                "PutObject",
            )


class FakeConsumer:
    def __init__(self, result=None):
        self.result = result
        self.commits = 0

    def commit(self, asynchronous):
        assert asynchronous is False
        self.commits += 1
        return self.result


class FailedPartition:
    error = RuntimeError("commit failed")


def create_batch():
    batch = {(table, 0): [] for table in kafka_to_s3.TABLES}
    batch[("data_data", 0)].append(
        (42, json.dumps({"payload": {"op": "c"}}))
    )
    return batch


def test_s3_endpoint_uses_path_style(monkeypatch):
    monkeypatch.setenv("S3_ENDPOINT_URL", "http://s3mock:9090")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test")

    client = kafka_to_s3.create_s3_client()

    assert client.meta.config.s3["addressing_style"] == "path"


def test_s3_retry_keeps_key_and_commits_after_write(monkeypatch):
    s3 = FakeS3(fail_once=True)
    consumer = FakeConsumer()
    operations = []
    put_object = s3.put_object

    def record_upload(**kwargs):
        operations.append("upload")
        put_object(**kwargs)

    def commit(asynchronous):
        assert s3.uploads
        operations.append("commit")
        return []

    s3.put_object = record_upload
    consumer.commit = commit
    monkeypatch.setattr(kafka_to_s3.time, "sleep", lambda _: None)

    assert kafka_to_s3.flush_batch(
        consumer, s3, "test-bucket", create_batch(), 1
    ) == 0
    assert operations == ["upload", "upload", "commit"]
    assert s3.uploads[0]["Key"] == s3.uploads[1]["Key"]


def test_failed_kafka_commit_keeps_batch_for_replay():
    batch = create_batch()
    consumer = FakeConsumer(result=[FailedPartition()])
    s3 = FakeS3()

    with pytest.raises(RuntimeError, match="Échec du commit Kafka"):
        kafka_to_s3.flush_batch(consumer, s3, "test-bucket", batch, 1)

    assert batch[("data_data", 0)]
