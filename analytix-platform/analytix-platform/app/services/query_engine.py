import re
import logging

import pandas as pd
from flask import current_app
from sqlalchemy import text

from app import db
from app.models.dataset import Dataset

logger = logging.getLogger(__name__)

BLOCKED_KEYWORDS = {"drop", "truncate", "alter", "create", "grant", "revoke"}
MAX_ROWS = None


def _get_max_rows():
    global MAX_ROWS
    if MAX_ROWS is None:
        MAX_ROWS = current_app.config.get("MAX_QUERY_ROWS", 10000)
    return MAX_ROWS


def validate_query(query_text):
    normalized = query_text.lower().strip()
    if not normalized.startswith("select"):
        raise ValueError("Only SELECT queries are allowed")

    tokens = set(re.findall(r"\b\w+\b", normalized))
    dangerous = tokens.intersection(BLOCKED_KEYWORDS)
    if dangerous:
        raise ValueError(f"Query contains blocked keywords: {', '.join(dangerous)}")

    if normalized.count(";") > 1:
        raise ValueError("Multiple statements not allowed")

    return True


def substitute_params(query_text, params):
    if not params:
        return query_text

    result = query_text
    for key, value in params.items():
        placeholder = "{{" + key + "}}"
        if placeholder in result:
            if isinstance(value, str):
                escaped = value.replace("'", "''")
                result = result.replace(placeholder, f"'{escaped}'")
            elif isinstance(value, (int, float)):
                result = result.replace(placeholder, str(value))
            elif isinstance(value, list):
                items = []
                for item in value:
                    if isinstance(item, str):
                        items.append(f"'{item.replace(chr(39), chr(39)+chr(39))}'")
                    else:
                        items.append(str(item))
                result = result.replace(placeholder, ", ".join(items))
            else:
                result = result.replace(placeholder, str(value))

    return result


def execute_report_query(query_text, params=None, dataset_id=None):
    validate_query(query_text)

    final_query = substitute_params(query_text, params)

    max_rows = _get_max_rows()
    if "limit" not in final_query.lower():
        final_query = final_query.rstrip(";") + f" LIMIT {max_rows}"

    if dataset_id:
        dataset = db.session.get(Dataset, dataset_id)
        if dataset and dataset.storage_path:
            return _query_file_dataset(dataset.storage_path, final_query, max_rows)

    result = db.session.execute(text(final_query))
    columns = list(result.keys())
    rows = [dict(zip(columns, row)) for row in result.fetchall()]

    return {"columns": columns, "rows": rows, "row_count": len(rows)}


def _query_file_dataset(file_path, query_text, max_rows):
    if file_path.endswith(".csv"):
        df = pd.read_csv(file_path)
    elif file_path.endswith(".xlsx"):
        df = pd.read_excel(file_path)
    elif file_path.endswith(".json"):
        df = pd.read_json(file_path)
    elif file_path.endswith(".parquet"):
        df = pd.read_parquet(file_path)
    else:
        raise ValueError("Unsupported file format")

    df = df.head(max_rows)
    return {
        "columns": list(df.columns),
        "rows": df.to_dict(orient="records"),
        "row_count": len(df),
    }
