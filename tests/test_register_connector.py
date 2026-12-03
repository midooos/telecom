"""Tests de l'enregistrement du connecteur Debezium."""

from urllib.error import HTTPError

from ingestion import register_connector


def test_wait_for_running_retries_temporary_not_found(monkeypatch):
    responses = iter(
        [
            HTTPError("http://connect/status", 404, "Not Found", None, None),
            {
                "connector": {"state": "RUNNING"},
                "tasks": [{"state": "RUNNING"}],
            },
        ]
    )
    requests = []

    def request_json(url):
        requests.append(url)
        response = next(responses)
        if isinstance(response, HTTPError):
            raise response
        return response

    monkeypatch.setattr(register_connector, "request_json", request_json)
    monkeypatch.setattr(register_connector.time, "sleep", lambda _: None)

    register_connector.wait_for_running(
        "http://localhost:8083", "telecom-connector"
    )

    assert len(requests) == 2
