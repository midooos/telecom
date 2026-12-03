"""Enregistre et vérifie le connecteur Debezium PostgreSQL."""

import json
import logging
import os
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
CONNECTOR_FILE = ROOT / "infra" / "debezium" / "telecom-connector.json"
STATUS_TIMEOUT_SECONDS = 120
LOGGER = logging.getLogger(__name__)


def request_json(url, method="GET", payload=None):
    """Envoie une requête JSON à l'API Kafka Connect."""
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {} if data is None else {"Content-Type": "application/json"}
    request = Request(url, data=data, headers=headers, method=method)
    with urlopen(request, timeout=15) as response:
        body = response.read()
    return {} if not body else json.loads(body)


def load_connector_config():
    """Charge le JSON et injecte les paramètres Postgres depuis .env."""
    load_dotenv(ROOT / ".env")
    required = ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB")
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise RuntimeError(f"Variables Postgres manquantes : {', '.join(missing)}")

    with CONNECTOR_FILE.open(encoding="utf-8") as file:
        connector = json.load(file)
    connector["config"].update(
        {
            "database.user": os.environ["POSTGRES_USER"],
            "database.password": os.environ["POSTGRES_PASSWORD"],
            "database.dbname": os.environ["POSTGRES_DB"],
        }
    )
    return connector


def wait_for_running(base_url, name):
    """Attend l'état RUNNING ou signale l'échec du connecteur."""
    deadline = time.monotonic() + STATUS_TIMEOUT_SECONDS
    status_url = f"{base_url}/connectors/{quote(name, safe='')}/status"

    while time.monotonic() < deadline:
        try:
            status = request_json(status_url)
        except HTTPError as error:
            if error.code != 404:
                raise
            LOGGER.info(
                "Connecteur %s pas encore visible dans l'API; nouvelle tentative.",
                name,
            )
            time.sleep(2)
            continue
        connector_state = status.get("connector", {}).get("state")
        task_states = [task.get("state") for task in status.get("tasks", [])]
        if connector_state == "FAILED" or "FAILED" in task_states:
            raise RuntimeError(
                f"Connecteur {name} en échec; consultez les logs Kafka Connect."
            )
        if connector_state == "RUNNING" and all(
            state == "RUNNING" for state in task_states
        ):
            LOGGER.info("Connecteur %s : RUNNING", name)
            return
        time.sleep(2)

    raise TimeoutError(f"Le connecteur {name} n'est pas RUNNING après le délai prévu.")


def main():
    """Crée ou met à jour le connecteur via l'API REST."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    connector = load_connector_config()
    base_url = os.getenv("CONNECT_URL", "http://localhost:8083").rstrip("/")
    name = connector["name"]
    connectors_url = f"{base_url}/connectors"
    existing_connectors = request_json(connectors_url)

    if name in existing_connectors:
        request_json(
            f"{connectors_url}/{quote(name, safe='')}/config",
            method="PUT",
            payload=connector["config"],
        )
        LOGGER.info("Configuration mise à jour : %s", name)
    else:
        request_json(connectors_url, method="POST", payload=connector)
        LOGGER.info("Connecteur enregistré : %s", name)

    wait_for_running(base_url, name)


if __name__ == "__main__":
    main()
