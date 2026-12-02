"""Orchestre le chargement RAW et les transformations dbt."""

import logging
import os
from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.operators.bash import BashOperator

ALERT_EMAIL = os.getenv("ALERT_EMAIL", "").strip()
DBT = "/home/airflow/dbt_venv/bin/dbt"
DBT_PROJECT = "/opt/airflow/dbt"


def report_failure(context):
    """Écrit le contexte de la tâche en échec dans les logs."""
    task_instance = context["task_instance"]
    logging.getLogger(__name__).error(
        "Échec du DAG %s, tâche %s, exécution %s",
        task_instance.dag_id,
        task_instance.task_id,
        context.get("run_id", "inconnu"),
    )


default_args = {
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "retry_exponential_backoff": True,
    "on_failure_callback": report_failure,
    "email": [ALERT_EMAIL] if ALERT_EMAIL else None,
    "email_on_failure": bool(ALERT_EMAIL),
}

with DAG(
    dag_id="telecom_pipeline",
    default_args=default_args,
    schedule="@daily",
    catchup=False,
    max_active_runs=1,
    start_date=pendulum.datetime(2024, 1, 1, tz="UTC"),
    tags=["telecom"],
) as dag:
    load_raw = BashOperator(
        task_id="load_raw",
        bash_command="/home/airflow/dbt_venv/bin/python /opt/airflow/dags/load_raw.py",
    )

    dbt_silver = BashOperator(
        task_id="dbt_silver",
        bash_command=f"cd {DBT_PROJECT} && {DBT} run --select tag:silver",
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=f"cd {DBT_PROJECT} && {DBT} test --select tag:silver",
    )

    dbt_gold = BashOperator(
        task_id="dbt_gold",
        bash_command=f"cd {DBT_PROJECT} && {DBT} run --select tag:gold",
    )

    load_raw >> dbt_silver >> dbt_test >> dbt_gold
