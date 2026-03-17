import pytest

from app.services.query_engine import validate_query, substitute_params


class TestQueryValidation:
    def test_valid_select(self):
        assert validate_query("SELECT * FROM users") is True

    def test_blocks_drop(self):
        with pytest.raises(ValueError, match="blocked keywords"):
            validate_query("DROP TABLE users")

    def test_blocks_non_select(self):
        with pytest.raises(ValueError, match="Only SELECT"):
            validate_query("INSERT INTO users VALUES (1)")

    def test_blocks_multiple_statements(self):
        with pytest.raises(ValueError, match="Multiple statements"):
            validate_query("SELECT 1; SELECT 2;")

    def test_case_insensitive_select(self):
        assert validate_query("select id from users") is True

    def test_blocks_truncate(self):
        with pytest.raises(ValueError):
            validate_query("TRUNCATE TABLE audit_logs")


class TestParamSubstitution:
    def test_string_param(self):
        result = substitute_params(
            "SELECT * FROM users WHERE name = {{name}}", {"name": "alice"}
        )
        assert "'alice'" in result

    def test_integer_param(self):
        result = substitute_params(
            "SELECT * FROM orders WHERE id = {{order_id}}", {"order_id": 42}
        )
        assert "42" in result

    def test_list_param(self):
        result = substitute_params(
            "SELECT * FROM users WHERE id IN ({{ids}})", {"ids": [1, 2, 3]}
        )
        assert "1, 2, 3" in result

    def test_no_params(self):
        query = "SELECT COUNT(*) FROM events"
        assert substitute_params(query, {}) == query

    def test_escapes_single_quotes(self):
        result = substitute_params(
            "SELECT * FROM users WHERE name = {{name}}", {"name": "O'Brien"}
        )
        assert "O''Brien" in result
