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
    / "get-registrations"
    / "app.py"
)

module_spec = importlib.util.spec_from_file_location(
    "get_registrations_app",
    module_path
)

get_registrations_app = importlib.util.module_from_spec(
    module_spec
)

module_spec.loader.exec_module(
    get_registrations_app
)


def decode_body(response):
    return json.loads(response["body"])


def test_get_registrations_returns_every_page():
    fake_table = MagicMock()

    fake_table.query.side_effect = [
        {
            "Items": [
                {
                    "registrationId": "registration-001",
                    "email": "edmund@example.com",
                    "createdAt": "2026-08-04T10:00:00Z",
                    "ticketNumber": Decimal("10")
                }
            ],
            "LastEvaluatedKey": {
                "registrationId": "registration-001",
                "email": "edmund@example.com"
            }
        },
        {
            "Items": [
                {
                    "registrationId": "registration-002",
                    "email": "edmund@example.com",
                    "createdAt": "2026-08-05T10:00:00Z",
                    "ticketNumber": Decimal("20")
                }
            ]
        }
    ]

    with patch.object(
        get_registrations_app,
        "get_registrations_table",
        return_value=fake_table
    ):
        response = get_registrations_app.lambda_handler(
            {
                "pathParameters": {
                    "email": "EDMUND%40EXAMPLE.COM"
                }
            },
            None
        )

    body = decode_body(response)

    assert response["statusCode"] == 200
    assert body["count"] == 2

    assert (
        body["registrations"][0]["registrationId"]
        == "registration-002"
    )

    assert (
        body["registrations"][0]["ticketNumber"]
        == 20
    )

    assert fake_table.query.call_count == 2

    first_query = fake_table.query.call_args_list[0].kwargs
    second_query = fake_table.query.call_args_list[1].kwargs

    assert first_query["IndexName"] == "email-index"

    assert second_query["ExclusiveStartKey"] == {
        "registrationId": "registration-001",
        "email": "edmund@example.com"
    }


def test_get_registrations_rejects_missing_email():
    response = get_registrations_app.lambda_handler(
        {
            "pathParameters": {}
        },
        None
    )

    body = decode_body(response)

    assert response["statusCode"] == 400
    assert body == {
        "error": "Email address is required"
    }


def test_get_registrations_rejects_invalid_email():
    response = get_registrations_app.lambda_handler(
        {
            "pathParameters": {
                "email": "not-an-email"
            }
        },
        None
    )

    body = decode_body(response)

    assert response["statusCode"] == 400
    assert body == {
        "error": "Email address is invalid"
    }


def test_get_registrations_handles_dynamodb_error():
    fake_table = MagicMock()

    fake_table.query.side_effect = ClientError(
        {
            "Error": {
                "Code": "InternalServerError",
                "Message": "DynamoDB failed"
            }
        },
        "Query"
    )

    with patch.object(
        get_registrations_app,
        "get_registrations_table",
        return_value=fake_table
    ):
        response = get_registrations_app.lambda_handler(
            {
                "pathParameters": {
                    "email": "edmund@example.com"
                }
            },
            None
        )

    body = decode_body(response)

    assert response["statusCode"] == 500
    assert body == {
        "error": "Could not retrieve registrations"
    }