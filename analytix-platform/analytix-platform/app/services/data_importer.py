import os
import json
import logging
import tempfile

import boto3
import httpx
from flask import current_app

logger = logging.getLogger(__name__)


def import_from_s3(bucket, key, local_path=None):
    s3 = boto3.client(
        "s3",
        region_name=current_app.config.get("S3_REGION", "us-east-1"),
    )

    if not local_path:
        ext = os.path.splitext(key)[1]
        fd, local_path = tempfile.mkstemp(suffix=ext, dir=current_app.config["UPLOAD_FOLDER"])
        os.close(fd)

    s3.download_file(bucket, key, local_path)
    logger.info(f"Downloaded s3://{bucket}/{key} to {local_path}")
    return local_path


def import_from_url(url, local_path=None, headers=None, timeout=30):
    if not local_path:
        ext = os.path.splitext(url.split("?")[0])[1] or ".csv"
        fd, local_path = tempfile.mkstemp(suffix=ext, dir=current_app.config["UPLOAD_FOLDER"])
        os.close(fd)

    with httpx.stream("GET", url, headers=headers or {}, timeout=timeout, follow_redirects=True) as resp:
        resp.raise_for_status()
        with open(local_path, "wb") as f:
            for chunk in resp.iter_bytes(chunk_size=8192):
                f.write(chunk)

    logger.info(f"Downloaded {url} to {local_path}")
    return local_path


def import_from_json_api(url, headers=None, params=None, data_path=None, timeout=30):
    resp = httpx.get(url, headers=headers or {}, params=params or {}, timeout=timeout)
    resp.raise_for_status()

    payload = resp.json()
    if data_path:
        for key in data_path.split("."):
            payload = payload[key]

    if isinstance(payload, list):
        ext = ".json"
        fd, local_path = tempfile.mkstemp(suffix=ext, dir=current_app.config["UPLOAD_FOLDER"])
        os.close(fd)
        with open(local_path, "w") as f:
            json.dump(payload, f)
        return local_path

    raise ValueError("Expected a list of records from API response")


def validate_import_source(source_type, config):
    if source_type == "s3":
        required = {"bucket", "key"}
    elif source_type == "url":
        required = {"url"}
    elif source_type == "api":
        required = {"url"}
    else:
        raise ValueError(f"Unknown import source type: {source_type}")

    missing = required - set(config.keys())
    if missing:
        raise ValueError(f"Missing required fields: {', '.join(missing)}")

    return True
