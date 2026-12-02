FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir \
    "boto3>=1.34,<2" \
    "confluent-kafka>=2.3,<3" \
    "python-dotenv>=1.0,<2"

COPY kafka_to_s3.py /app/ingestion/kafka_to_s3.py

CMD ["python", "-u", "/app/ingestion/kafka_to_s3.py"]
