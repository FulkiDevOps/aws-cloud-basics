"""Small tasks API: POST /tasks creates a task, GET /tasks/{id} reads it."""
import base64
import json
import os
import time
import uuid

import boto3
from botocore.exceptions import ClientError

MAX_TITLE = 200
KEEP_SECONDS = 24 * 60 * 60  # demo data is removed after a day

_table = None


def table():
    global _table
    if _table is None:  # created once and reused while the function stays warm
        _table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
    return _table


def reply(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def create_task(event):
    try:
        raw = event.get("body") or ""
        if event.get("isBase64Encoded"):
            raw = base64.b64decode(raw).decode("utf-8")
        data = json.loads(raw)
    except ValueError:
        return reply(400, {"error": "The body must be valid JSON"})
    title = data.get("title") if isinstance(data, dict) else None
    if not isinstance(title, str) or not title.strip() or len(title) > MAX_TITLE:
        return reply(400, {"error": f"'title' must be text of 1 to {MAX_TITLE} characters"})
    task = {"id": str(uuid.uuid4()), "title": title.strip()}
    table().put_item(Item={**task, "expires_at": int(time.time()) + KEEP_SECONDS})
    return reply(201, task)


def get_task(event):
    item = table().get_item(Key={"id": event["pathParameters"]["id"]}).get("Item")
    # DynamoDB can take a while to delete expired items, so check here as well
    if not item or item["expires_at"] < time.time():
        return reply(404, {"error": "Task not found"})
    return reply(200, {"id": item["id"], "title": item["title"]})


ROUTES = {"POST /tasks": create_task, "GET /tasks/{id}": get_task}


def handler(event, context):
    route = ROUTES.get(event.get("routeKey"))
    if route is None:
        return reply(404, {"error": "Route not found"})
    try:
        return route(event)
    except ClientError as error:
        print(json.dumps({"level": "error", "route": event["routeKey"],
                          "code": error.response["Error"]["Code"]}))
        return reply(500, {"error": "Something went wrong"})
