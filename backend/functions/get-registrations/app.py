import json
import logging
import os
import re
from decimal import Decimal
from urllib.parse import unquote

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError


logger = logging.getLogger()
logger.setLevel(logging.INFO)

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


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


def extract_email(event):
    path_parameters = event.get("pathParameters") or {}
    email = path_parameters.get("email")

    if not isinstance(email, str) or not email.strip():
        return None, "Email address is required"

    email = unquote(email).strip().lower()

    if len(email) > 254 or not EMAIL_PATTERN.match(email):
        return None, "Email address is invalid"

    return email, None


def lambda_handler(event, context):
    email, email_error = extract_email(event)

    if email_error:
        return create_response(
            400,
            {
                "error": email_error
            }
        )

    try:
        table = get_registrations_table()
        registrations = []
        query_options = {
            "IndexName": "email-index",
            "KeyConditionExpression": Key("email").eq(email)
        }

        while True:
            result = table.query(**query_options)

            registrations.extend(
                result.get("Items", [])
            )

            last_key = result.get("LastEvaluatedKey")

            if not last_key:
                break

            query_options["ExclusiveStartKey"] = last_key

        registrations.sort(
            key=lambda item: item.get("createdAt", ""),
            reverse=True
        )

        logger.info(
            "Retrieved %s registrations",
            len(registrations)
        )

        return create_response(
            200,
            {
                "registrations": registrations,
                "count": len(registrations)
            }
        )

    except ClientError:
        logger.exception(
            "DynamoDB failed while retrieving registrations"
        )

        return create_response(
            500,
            {
                "error": "Could not retrieve registrations"
            }
        )

    except Exception:
        logger.exception(
            "Unexpected registration lookup error"
        )

        return create_response(
            500,
            {
                "error": "Could not retrieve registrations"
            }
        )