import pytest


class TestAdmin:
    def test_list_users_as_admin(self, client, auth_headers, regular_user):
        resp = client.get("/api/v1/admin/users", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.get_json()["total"] >= 2

    def test_list_users_as_regular(self, client, user_headers):
        resp = client.get("/api/v1/admin/users", headers=user_headers)
        assert resp.status_code == 403

    def test_update_user_department(self, client, auth_headers, regular_user):
        resp = client.patch(
            f"/api/v1/admin/users/{regular_user.id}",
            headers=auth_headers,
            json={"department": "Marketing"},
        )
        assert resp.status_code == 200
        assert resp.get_json()["user"]["department"] == "Marketing"

    def test_system_stats(self, client, auth_headers):
        resp = client.get("/api/v1/admin/stats", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "users" in data
        assert "reports" in data

    def test_audit_log(self, client, auth_headers, regular_user):
        client.post("/api/v1/auth/login", json={
            "username": "testuser",
            "password": "TestPassword123!",
        })

        resp = client.get("/api/v1/admin/audit-log", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.get_json()["total"] >= 0
