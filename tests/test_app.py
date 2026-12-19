import json

import boto3
import pytest
from moto import mock_aws

import app


@pytest.fixture(autouse=True)
def fake_table(monkeypatch):
    """A DynamoDB table in memory: the tests never call AWS."""
    for name in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(name, "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("TABLE_NAME", "tasks")
    with mock_aws():
        boto3.client("dynamodb").create_table(
            TableName="tasks", BillingMode="PAY_PER_REQUEST",
            AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
            KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}])
        monkeypatch.setattr(app, "_table", None)
        yield


def call(route, body=None, task_id=None):
    response = app.handler(
        {"routeKey": route, "body": body, "pathParameters": {"id": task_id}}, None)
    return response["statusCode"], json.loads(response["body"])


def test_create_and_read_a_task():
    status, task = call("POST /tasks", json.dumps({"title": " Buy paint "}))
    assert status == 201
    assert task["title"] == "Buy paint"
    assert call("GET /tasks/{id}", task_id=task["id"]) == (200, task)


@pytest.mark.parametrize("body", [
    None, "not json", "[]", "{}", '{"title": 5}', '{"title": "  "}',
    json.dumps({"title": "x" * 201})])
def test_rejects_invalid_input(body):
    assert call("POST /tasks", body)[0] == 400


def test_unknown_task_and_route():
    assert call("GET /tasks/{id}", task_id="missing")[0] == 404
    assert call("DELETE /tasks")[0] == 404


def test_expired_task_is_not_returned(monkeypatch):
    monkeypatch.setattr(app, "KEEP_SECONDS", -10)
    _, task = call("POST /tasks", '{"title": "old"}')
    assert call("GET /tasks/{id}", task_id=task["id"])[0] == 404


def test_database_error_hides_details(monkeypatch):
    monkeypatch.setenv("TABLE_NAME", "does-not-exist")
    assert call("POST /tasks", '{"title": "a"}') == (500, {"error": "Something went wrong"})
