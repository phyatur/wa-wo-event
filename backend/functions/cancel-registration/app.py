import json
import logging
import os
from decimal import Decimal
from urllib.parse import unquote

import boto3
from botocore.exceptions import ClientError


logger = logging.getLogger()
logger.setLevel(logging.INFO)


def get_registrations_table():
    dynamodb = boto3.resource("dynamodb")

    return dynamodb.Table(
        os.environ["REGISTRATIONS_TABLE"]
    )


def convert_decimal(value):
    if isinstance(value, Decimal):
        if value % 1 == 0:
            return int(value)

        return float(value)

    raise TypeError(f"Cannot convert {type(value)} to JSON")


def create_response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*"
        },
        "body": json.dumps(body, default=convert_decimal)
    }


def extract_registration_id(event):
    path_parameters = event.get("pathParameters") or {}
    registration_id = path_parameters.get("id")

    if (
        not isinstance(registration_id, str)
        or not registration_id.strip()
    ):
        return None, "Registration ID is required"

    registration_id = unquote(
        registration_id
    ).strip()

    if len(registration_id) > 100:
        return None, "Registration ID is invalid"

    return registration_id, None


def lambda_handler(event, context):
    registration_id, id_error = extract_registration_id(
        event
    )

    if id_error:
        return create_response(
            400,
            {
                "error": id_error
            }
        )

    try:
        table = get_registrations_table()

        result = table.delete_item(
            Key={
                "registrationId": registration_id
            },
            ConditionExpression=(
                "attribute_exists(registrationId)"
            ),
            ReturnValues="ALL_OLD"
        )

        deleted_registration = result.get("Attributes")

        logger.info(
            "Cancelled registration %s",
            registration_id
        )

        return create_response(
            200,
            {
                "message": (
                    "Registration cancelled successfully"
                ),
                "registration": deleted_registration
            }
        )

    except ClientError as error:
        error_code = error.response.get(
            "Error",
            {}
        ).get("Code")

        if error_code == "ConditionalCheckFailedException":
            return create_response(
                404,
                {
                    "error": "Registration not found"
                }
            )

        logger.exception(
            "DynamoDB failed while cancelling registration"
        )

        return create_response(
            500,
            {
                "error": "Could not cancel registration"
            }
        )

    except Exception:
        logger.exception(
            "Unexpected cancellation error"
        )

        return create_response(
            500,
            {
                "error": "Could not cancel registration"
            }
        )