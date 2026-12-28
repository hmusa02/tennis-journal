"""The committed n8n workflow: it does what the spec says and contains no secrets."""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EXPORT = ROOT / "automations" / "match-reminder.json"
NODE_NAMES = ["Schedule Trigger", "Settings", "HTTP Request", "Send Email"]
API_URL = "http://host.docker.internal:8000"
FROM_EMAIL = "reminders@example.com"
EMAIL_PATTERN = r"[\w.+-]+@[\w-]+\.[\w.-]+"


@pytest.fixture(scope="module")
def workflow() -> dict:
    return json.loads(EXPORT.read_text())


@pytest.fixture(scope="module")
def nodes(workflow) -> dict[str, dict]:
    return {node["name"]: node for node in workflow["nodes"]}


def test_holds_only_the_workflow_itself(workflow):
    """n8n also exports the owner, instance details and pinned test data."""
    assert set(workflow) == {"name", "nodes", "connections", "settings"}


def test_nodes_run_in_order(workflow):
    assert [node["name"] for node in workflow["nodes"]] == NODE_NAMES
    links = {
        source: [target["node"] for output in outputs["main"] for target in output]
        for source, outputs in workflow["connections"].items()
    }
    assert links == {source: [target] for source, target in zip(NODE_NAMES, NODE_NAMES[1:])}


def test_credentials_are_only_names(nodes):
    assert {name: node["credentials"] for name, node in nodes.items() if "credentials" in node} == {
        "HTTP Request": {"httpHeaderAuth": {"id": None, "name": "Tennis Journal API key"}},
        "Send Email": {"smtp": {"id": None, "name": "SMTP account"}},
    }


def test_api_key_header_is_not_written_into_the_request(nodes):
    parameters = nodes["HTTP Request"]["parameters"]

    assert parameters["genericAuthType"] == "httpHeaderAuth"
    assert "headerParameters" not in parameters
    assert "x-api-key" not in EXPORT.read_text().lower()


def test_settings_hold_the_only_url_and_email_address(nodes):
    settings = {
        item["name"]: item["value"]
        for item in nodes["Settings"]["parameters"]["assignments"]["assignments"]
    }

    assert settings == {"api_url": API_URL, "from_email": FROM_EMAIL}
    assert re.findall(r"https?://[^\s\"]+", EXPORT.read_text()) == [API_URL]
    assert re.findall(EMAIL_PATTERN, EXPORT.read_text()) == [FROM_EMAIL]


def test_runs_daily_at_18_in_sarajevo(workflow, nodes):
    assert nodes["Schedule Trigger"]["parameters"]["rule"] == {"interval": [{"triggerAtHour": 18}]}
    assert workflow["settings"]["timezone"] == "Europe/Sarajevo"


def test_n8n_itself_runs_in_the_same_timezone():
    """The import in the n8n editor drops the workflow's timezone and uses this one."""
    assert "GENERIC_TIMEZONE: Europe/Sarajevo\n" in (ROOT / "docker-compose.yml").read_text()


def test_request_waits_for_a_sleeping_api(nodes):
    request = nodes["HTTP Request"]

    assert request["parameters"]["url"] == "={{ $json.api_url }}/api/reminders/tomorrow"
    assert request["parameters"]["options"]["timeout"] == 120_000
    assert (request["retryOnFail"], request["maxTries"], request["waitBetweenTries"]) == (True, 5, 5000)


def test_one_failed_email_neither_stops_the_others_nor_is_sent_twice(nodes):
    assert nodes["Send Email"]["onError"] == "continueRegularOutput"
    assert "retryOnFail" not in nodes["Send Email"]
