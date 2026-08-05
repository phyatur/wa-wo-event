import importlib.util
import json
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock, patch

from botocore.exceptions import ClientError


module_path = (
    Path(__file__).parent.parent
    / "backend"
    / "functions"
    / "list-events"
    / "app.py"
)

module_spec = importlib.util.spec_from_file_location(
    "list_events_app",
    module_path
)

list_events_app = importlib.util.module_from_spec(module_spec)
module_spec.loader.exec_module(list_events_app)


def test_list_events_returns_every_page():
    fake_table = MagicMock()

    fake_table.scan.side_effect = [
        {
            "Items": [
                {
                    "eventId": "event-002",
                    "name": "Cloud Solutions Summit",
                    "date": "2026-06-28",
                    "capacity": Decimal("50")
                }
            ],
            "LastEvaluatedKey": {
                "eventId": "event-002"
            }
        },
        {
            "Items": [
                {
                    "eventId": "event-001",
                    "name": "AWS Workshop Accra 2026",
                    "date": "2026-05-15",
                    "capacity": Decimal("100")
                }
            ]
        }
    ]

    with patch.object(
        list_events_app,
        "get_events_table",
        return_value=fake_table
    ):
        response = list_events_app.lambda_handler({}, None)

    body = json.loads(response["body"])

    assert response["statusCode"] == 200
    assert body["count"] == 2
    assert body["events"][0]["eventId"] == "event-001"
    assert body["events"][0]["capacity"] == 100
    assert fake_table.scan.call_count == 2

    fake_table.scan.assert_any_call()
    fake_table.scan.assert_any_call(
        ExclusiveStartKey={
            "eventId": "event-002"
        }
    )


def test_list_events_handles_dynamodb_error():
    fake_table = MagicMock()

    fake_table.scan.side_effect = ClientError(
        {
            "Error": {
                "Code": "InternalServerError",
                "Message": "DynamoDB failed"
            }
        },
        "Scan"
    )

    with patch.object(
        list_events_app,
        "get_events_table",
        return_value=fake_table
    ):
        response = list_events_app.lambda_handler({}, None)

    body = json.loads(response["body"])

    assert response["statusCode"] == 500
    assert body == {
        "error": "Could not retrieve events"
    }