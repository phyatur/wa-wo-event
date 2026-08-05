import json
import logging
import os
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError


logger = logging.getLogger()
logger.setLevel(logging.INFO)


def get_events_table():
    table_name = os.environ["EVENTS_TABLE"]
    dynamodb = boto3.resource("dynamodb")
    return dynamodb.Table(table_name)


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


def lambda_handler(event, context):
    try:
        table = get_events_table()
        events = []
        scan_options = {}

        while True:
            result = table.scan(**scan_options)
            events.extend(result.get("Items", []))

            last_key = result.get("LastEvaluatedKey")

            if not last_key:
                break

            scan_options["ExclusiveStartKey"] = last_key

        events.sort(key=lambda item: item.get("date", ""))

        logger.info("Retrieved %s events", len(events))

        return create_response(
            200,
            {
                "events": events,
                "count": len(events)
            }
        )

    except ClientError:
        logger.exception("DynamoDB failed while retrieving events")

        return create_response(
            500,
            {
                "error": "Could not retrieve events"
            }
        )