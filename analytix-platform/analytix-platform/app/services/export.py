import os
import csv
import json
import tempfile
import logging
import datetime

import pandas as pd
from flask import current_app

logger = logging.getLogger(__name__)


def export_to_csv(data, filename=None):
    if not filename:
        filename = f"export_{datetime.datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"

    export_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], "exports")
    os.makedirs(export_dir, exist_ok=True)
    filepath = os.path.join(export_dir, filename)

    rows = data.get("rows", [])
    columns = data.get("columns", [])

    if not rows:
        return None

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    return filepath


def export_to_json(data, filename=None):
    if not filename:
        filename = f"export_{datetime.datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"

    export_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], "exports")
    os.makedirs(export_dir, exist_ok=True)
    filepath = os.path.join(export_dir, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data.get("rows", []), f, indent=2, default=str)

    return filepath


def export_to_excel(data, filename=None):
    if not filename:
        filename = f"export_{datetime.datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.xlsx"

    export_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], "exports")
    os.makedirs(export_dir, exist_ok=True)
    filepath = os.path.join(export_dir, filename)

    rows = data.get("rows", [])
    df = pd.DataFrame(rows)
    df.to_excel(filepath, index=False)

    return filepath


EXPORTERS = {
    "csv": export_to_csv,
    "json": export_to_json,
    "xlsx": export_to_excel,
}


def export_report_data(data, fmt="csv", filename=None):
    exporter = EXPORTERS.get(fmt)
    if not exporter:
        raise ValueError(f"Unsupported export format: {fmt}")
    return exporter(data, filename)
