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
    / "cancel-registration"
    / "app.py"
)

module_spec = importlib.util.spec_from_file_location(
    "cancel_registration_app",
    module_path
)

cancel_registration_app = importlib.util.module_from_spec(
    module_spec
)

module_spec.loader.exec_module(
    cancel_registration_app
)


def decode_body(response):
    return json.loads(response["body"])


def test_cancel_registration_deletes_record():
    fake_table = MagicMock()

    fake_table.delete_item.return_value = {
        "Attributes": {
            "registrationId": "registration-001",
            "eventId": "event-001",
            "email": "edmund@example.com",
            "ticketNumber": Decimal("10")
        }
    }

    with patch.object(
        cancel_registration_app,
        "get_registrations_table",
        return_value=fake_table
    ):
        response = cancel_registration_app.lambda_handler(
            {
                "pathParameters": {
                    "id": "registration-001"
                }
            },
            None
        )

    body = decode_body(response)

    assert response["statusCode"] == 200
    assert body["message"] == (
        "Registration cancelled successfully"
    )

    assert (
        body["registration"]["registrationId"]
        == "registration-001"
    )

    assert body["registration"]["ticketNumber"] == 10

    fake_table.delete_item.assert_called_once_with(
        Key={
            "registrationId": "registration-001"
        },
        ConditionExpression=(
            "attribute_exists(registrationId)"
        ),
        ReturnValues="ALL_OLD"
    )


def test_cancel_registration_rejects_missing_id():
    response = cancel_registration_app.lambda_handler(
        {
            "pathParameters": {}
        },
        None
    )

    body = decode_body(response)

    assert response["statusCode"] == 400
    assert body == {
        "error": "Registration ID is required"
    }


def test_cancel_registration_rejects_long_id():
    response = cancel_registration_app.lambda_handler(
        {
            "pathParameters": {
                "id": "a" * 101
            }
        },
        None
    )

    body = decode_body(response)

    assert response["statusCode"] == 400
    assert body == {
        "error": "Registration ID is invalid"
    }


def test_cancel_registration_returns_404_when_missing():
    fake_table = MagicMock()

    fake_table.delete_item.side_effect = ClientError(
        {
            "Error": {
                "Code": "ConditionalCheckFailedException",
                "Message": "Registration does not exist"
            }
        },
        "DeleteItem"
    )

    with patch.object(
        cancel_registration_app,
        "get_registrations_table",
        return_value=fake_table
    ):
        response = cancel_registration_app.lambda_handler(
            {
                "pathParameters": {
                    "id": "missing-registration"
                }
            },
            None
        )

    body = decode_body(response)

    assert response["statusCode"] == 404
    assert body == {
        "error": "Registration not found"
    }


def test_cancel_registration_handles_dynamodb_error():
    fake_table = MagicMock()

    fake_table.delete_item.side_effect = ClientError(
        {
            "Error": {
                "Code": "InternalServerError",
                "Message": "DynamoDB failed"
            }
        },
        "DeleteItem"
    )

    with patch.object(
        cancel_registration_app,
        "get_registrations_table",
        return_value=fake_table
    ):
        response = cancel_registration_app.lambda_handler(
            {
                "pathParameters": {
                    "id": "registration-001"
                }
            },
            None
        )

    body = decode_body(response)

    assert response["statusCode"] == 500
    assert body == {
        "error": "Could not cancel registration"
    }