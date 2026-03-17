import logging
import urllib.parse

from sqlalchemy import create_engine, text, inspect

logger = logging.getLogger(__name__)

SUPPORTED_DRIVERS = {
    "postgresql": "postgresql+psycopg2",
    "mysql": "mysql+pymysql",
    "mssql": "mssql+pyodbc",
    "sqlite": "sqlite",
}


def parse_connection_info(connection_string):
    parsed = urllib.parse.urlparse(connection_string)
    return {
        "scheme": parsed.scheme,
        "host": parsed.hostname,
        "port": parsed.port,
        "database": parsed.path.lstrip("/"),
        "username": parsed.username,
        "password": parsed.password,
    }


def test_connection(connection_string):
    try:
        engine = create_engine(connection_string, pool_pre_ping=True, pool_size=1)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        engine.dispose()
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


def list_tables(connection_string):
    engine = create_engine(connection_string, pool_pre_ping=True, pool_size=1)
    try:
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        return tables
    finally:
        engine.dispose()


def get_table_schema(connection_string, table_name):
    engine = create_engine(connection_string, pool_pre_ping=True, pool_size=1)
    try:
        inspector = inspect(engine)
        columns = inspector.get_columns(table_name)
        pk = inspector.get_pk_constraint(table_name)
        pk_cols = pk.get("constrained_columns", []) if pk else []

        schema = []
        for col in columns:
            schema.append({
                "name": col["name"],
                "type": str(col["type"]),
                "nullable": col.get("nullable", True),
                "default": str(col.get("default")) if col.get("default") else None,
                "is_primary_key": col["name"] in pk_cols,
            })
        return schema
    finally:
        engine.dispose()


def sample_data(connection_string, table_name, limit=20):
    engine = create_engine(connection_string, pool_pre_ping=True, pool_size=1)
    try:
        with engine.connect() as conn:
            result = conn.execute(text(f"SELECT * FROM {table_name} LIMIT :lim"), {"lim": limit})
            columns = list(result.keys())
            rows = [dict(zip(columns, row)) for row in result.fetchall()]
        return {"columns": columns, "rows": rows}
    finally:
        engine.dispose()
