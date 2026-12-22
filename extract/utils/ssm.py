"""Fetch secrets from AWS SSM Parameter Store at runtime.

Secrets are never written to disk or logged: they live only in memory for the
duration of the run.
"""

import json
import os

import boto3

DEFAULT_REGION = os.getenv("AWS_REGION", "eu-central-1")


def get_parameter(name: str, region: str = DEFAULT_REGION) -> dict | str:
    """Return an SSM parameter value, parsed as JSON when possible.

    WithDecryption=True works for both String and SecureString parameters, so the
    code stays correct if the parameter is ever upgraded to SecureString.
    """
    client = boto3.client("ssm", region_name=region)
    response = client.get_parameter(Name=name, WithDecryption=True)
    value = response["Parameter"]["Value"]
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value
