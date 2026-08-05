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
    / "register"
    / "app.py"
)

module_spec = importlib.util.spec_from_file_location(
    "register_app",
    module_path
)

register_app = importlib.util.module_from_spec(module_spec)
module_spec.loader.exec_module(register_app)


def invoke_registration(body):
    return register_app.lambda_handler(
        {
            "body": json.dumps(body)
        },
        None
    )


def decode_body(response):
    return json.loads(response["body"])


def test_register_creates_registration():
    fake_events_table = MagicMock()
    fake_registrations_table = MagicMock()

    fake_events_table.get_item.return_value = {
        "Item": {
            "eventId": "event-001",
            "status": "AVAILABLE",
            "availableSeats": Decimal("20")
        }
    }

    with patch.object(
        register_app,
        "get_tables",
        return_value=(
            fake_events_table,
            fake_registrations_table
        )
    ), patch.object(
        register_app.uuid,
        "uuid4",
        return_value="registration-001"
    ):
        response = invoke_registration(
            {
                "eventId": "event-001",
                "name": "Edmund Fiattor",
                "email": "EDMUND@EXAMPLE.COM"
            }
        )

    body = decode_body(response)

    assert response["statusCode"] == 201
    assert body["message"] == (
        "Registration completed successfully"
    )

    saved_item = (
        fake_registrations_table
        .put_item
        .call_args
        .kwargs["Item"]
    )

    assert saved_item["registrationId"] == "registration-001"
    assert saved_item["eventId"] == "event-001"
    assert saved_item["name"] == "Edmund Fiattor"
    assert saved_item["email"] == "edmund@example.com"
    assert saved_item["status"] == "CONFIRMED"
    assert saved_item["createdAt"].endswith("Z")


def test_register_rejects_invalid_fields():
    response = invoke_registration(
        {
            "eventId": "",
            "name": "E",
            "email": "not-an-email"
        }
    )

    body = decode_body(response)

    assert response["statusCode"] == 400
    assert body["error"] == "Validation failed"
    assert "eventId" in body["details"]
    assert "name" in body["details"]
    assert "email" in body["details"]


def test_register_rejects_invalid_json():
    response = register_app.lambda_handler(
        {
            "body": "{invalid-json"
        },
        None
    )

    body = decode_body(response)

    assert response["statusCode"] == 400
    assert body == {
        "error": "Request body must contain valid JSON"
    }


def test_register_returns_404_when_event_is_missing():
    fake_events_table = MagicMock()
    fake_registrations_table = MagicMock()

    fake_events_table.get_item.return_value = {}

    with patch.object(
        register_app,
        "get_tables",
        return_value=(
            fake_events_table,
            fake_registrations_table
        )
    ):
        response = invoke_registration(
            {
                "eventId": "missing-event",
                "name": "Edmund Fiattor",
                "email": "edmund@example.com"
            }
        )

    body = decode_body(response)

    assert response["statusCode"] == 404
    assert body == {
        "error": "Event not found"
    }

    fake_registrations_table.put_item.assert_not_called()


def test_register_rejects_unavailable_event():
    fake_events_table = MagicMock()
    fake_registrations_table = MagicMock()

    fake_events_table.get_item.return_value = {
        "Item": {
            "eventId": "event-001",
            "status": "FULL",
            "availableSeats": Decimal("0")
        }
    }

    with patch.object(
        register_app,
        "get_tables",
        return_value=(
            fake_events_table,
            fake_registrations_table
        )
    ):
        response = invoke_registration(
            {
                "eventId": "event-001",
                "name": "Edmund Fiattor",
                "email": "edmund@example.com"
            }
        )

    body = decode_body(response)

    assert response["statusCode"] == 409
    assert body == {
        "error": "Event is not available for registration"
    }

    fake_registrations_table.put_item.assert_not_called()


def test_register_handles_dynamodb_error():
    fake_events_table = MagicMock()
    fake_registrations_table = MagicMock()

    fake_events_table.get_item.side_effect = ClientError(
        {
            "Error": {
                "Code": "InternalServerError",
                "Message": "DynamoDB failed"
            }
        },
        "GetItem"
    )

    with patch.object(
        register_app,
        "get_tables",
        return_value=(
            fake_events_table,
            fake_registrations_table
        )
    ):
        response = invoke_registration(
            {
                "eventId": "event-001",
                "name": "Edmund Fiattor",
                "email": "edmund@example.com"
            }
        )

    body = decode_body(response)

    assert response["statusCode"] == 500
    assert body == {
        "error": "Could not create registration"
    }