import json
import logging
import os
import re
import uuid
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError


logger = logging.getLogger()
logger.setLevel(logging.INFO)

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def get_tables():
    dynamodb = boto3.resource("dynamodb")

    events_table = dynamodb.Table(
        os.environ["EVENTS_TABLE"]
    )

    registrations_table = dynamodb.Table(
        os.environ["REGISTRATIONS_TABLE"]
    )

    return events_table, registrations_table


def create_response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*"
        },
        "body": json.dumps(body)
    }


def parse_request_body(event):
    raw_body = event.get("body")

    if raw_body is None:
        return None, "Request body is required"

    try:
        body = (
            json.loads(raw_body)
            if isinstance(raw_body, str)
            else raw_body
        )
    except (json.JSONDecodeError, TypeError):
        return None, "Request body must contain valid JSON"

    if not isinstance(body, dict):
        return None, "Request body must be a JSON object"

    return body, None


def validate_registration(body):
    errors = {}

    event_id = body.get("eventId")
    name = body.get("name")
    email = body.get("email")

    if not isinstance(event_id, str) or not event_id.strip():
        errors["eventId"] = "Event ID is required"

    if not isinstance(name, str) or not name.strip():
        errors["name"] = "Name is required"
    elif len(name.strip()) < 2:
        errors["name"] = "Name must contain at least 2 characters"
    elif len(name.strip()) > 100:
        errors["name"] = "Name cannot exceed 100 characters"

    if not isinstance(email, str) or not email.strip():
        errors["email"] = "Email is required"
    elif len(email.strip()) > 254:
        errors["email"] = "Email cannot exceed 254 characters"
    elif not EMAIL_PATTERN.match(email.strip()):
        errors["email"] = "Email address is invalid"

    if errors:
        return None, errors

    return {
        "eventId": event_id.strip(),
        "name": name.strip(),
        "email": email.strip().lower()
    }, None


def lambda_handler(event, context):
    body, body_error = parse_request_body(event)

    if body_error:
        return create_response(
            400,
            {
                "error": body_error
            }
        )

    registration_data, validation_errors = validate_registration(body)

    if validation_errors:
        return create_response(
            400,
            {
                "error": "Validation failed",
                "details": validation_errors
            }
        )

    try:
        events_table, registrations_table = get_tables()

        event_result = events_table.get_item(
            Key={
                "eventId": registration_data["eventId"]
            }
        )

        event_record = event_result.get("Item")

        if not event_record:
            return create_response(
                404,
                {
                    "error": "Event not found"
                }
            )

        event_status = str(
            event_record.get("status", "AVAILABLE")
        ).upper()

        available_seats = event_record.get("availableSeats")

        event_is_closed = event_status in {
            "FULL",
            "CLOSED",
            "CANCELLED"
        }

        no_seats_available = (
            available_seats is not None
            and available_seats <= 0
        )

        if event_is_closed or no_seats_available:
            return create_response(
                409,
                {
                    "error": "Event is not available for registration"
                }
            )

        registration = {
            "registrationId": str(uuid.uuid4()),
            "eventId": registration_data["eventId"],
            "name": registration_data["name"],
            "email": registration_data["email"],
            "status": "CONFIRMED",
            "createdAt": datetime.now(
                timezone.utc
            ).isoformat().replace("+00:00", "Z")
        }

        registrations_table.put_item(
            Item=registration,
            ConditionExpression=(
                "attribute_not_exists(registrationId)"
            )
        )

        logger.info(
            "Created registration %s for event %s",
            registration["registrationId"],
            registration["eventId"]
        )

        return create_response(
            201,
            {
                "message": "Registration completed successfully",
                "registration": registration
            }
        )

    except ClientError as error:
        error_code = error.response.get(
            "Error",
            {}
        ).get("Code")

        if error_code == "ConditionalCheckFailedException":
            return create_response(
                409,
                {
                    "error": "Registration could not be created"
                }
            )

        logger.exception(
            "DynamoDB failed while creating registration"
        )

        return create_response(
            500,
            {
                "error": "Could not create registration"
            }
        )

    except Exception:
        logger.exception(
            "Unexpected registration error"
        )

        return create_response(
            500,
            {
                "error": "Could not create registration"
            }
        )