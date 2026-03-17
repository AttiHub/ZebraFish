import os
import logging

import pandas as pd

logger = logging.getLogger(__name__)

DTYPE_MAP = {
    "int64": "integer",
    "float64": "float",
    "object": "string",
    "bool": "boolean",
    "datetime64[ns]": "datetime",
    "category": "category",
}


def process_uploaded_file(file_path):
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".csv":
        df = pd.read_csv(file_path, nrows=0)
        row_count = sum(1 for _ in open(file_path)) - 1
    elif ext == ".xlsx":
        df = pd.read_excel(file_path)
        row_count = len(df)
    elif ext == ".json":
        df = pd.read_json(file_path)
        row_count = len(df)
    elif ext == ".parquet":
        df = pd.read_parquet(file_path)
        row_count = len(df)
    else:
        raise ValueError(f"Unsupported file type: {ext}")

    return {
        "row_count": row_count,
        "column_count": len(df.columns),
        "file_size": os.path.getsize(file_path),
    }


def infer_schema(file_path, sample_size=100):
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".csv":
        df = pd.read_csv(file_path, nrows=sample_size)
    elif ext == ".xlsx":
        df = pd.read_excel(file_path, nrows=sample_size)
    elif ext == ".json":
        df = pd.read_json(file_path)
        df = df.head(sample_size)
    elif ext == ".parquet":
        df = pd.read_parquet(file_path)
        df = df.head(sample_size)
    else:
        raise ValueError(f"Unsupported file type: {ext}")

    columns = []
    for col in df.columns:
        dtype_str = str(df[col].dtype)
        mapped_type = DTYPE_MAP.get(dtype_str, "string")
        nullable = df[col].isnull().any()

        samples = df[col].dropna().head(5).tolist()
        samples = [str(s) for s in samples]

        columns.append({
            "name": str(col),
            "dtype": mapped_type,
            "nullable": bool(nullable),
            "samples": samples,
        })

    return columns


def read_preview(file_path, limit=50):
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".csv":
        df = pd.read_csv(file_path, nrows=limit)
    elif ext == ".xlsx":
        df = pd.read_excel(file_path, nrows=limit)
    elif ext == ".json":
        df = pd.read_json(file_path)
        df = df.head(limit)
    elif ext == ".parquet":
        df = pd.read_parquet(file_path)
        df = df.head(limit)
    else:
        raise ValueError(f"Unsupported file type: {ext}")

    return df.to_dict(orient="records")
