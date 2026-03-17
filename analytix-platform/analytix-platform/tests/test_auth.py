import pytest


class TestAuth:
    def test_register_success(self, client):
        resp = client.post("/api/v1/auth/register", json={
            "email": "new@test.com",
            "username": "newuser",
            "password": "SecurePass1234!!",
            "display_name": "New User",
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert "token" in data
        assert data["user"]["username"] == "newuser"

    def test_register_duplicate_email(self, client, regular_user):
        resp = client.post("/api/v1/auth/register", json={
            "email": "user@test.com",
            "username": "different",
            "password": "SecurePass1234!!",
        })
        assert resp.status_code == 409

    def test_register_short_password(self, client):
        resp = client.post("/api/v1/auth/register", json={
            "email": "new@test.com",
            "username": "newuser",
            "password": "short",
        })
        assert resp.status_code == 400

    def test_login_success(self, client, regular_user):
        resp = client.post("/api/v1/auth/login", json={
            "username": "testuser",
            "password": "TestPassword123!",
        })
        assert resp.status_code == 200
        assert "token" in resp.get_json()

    def test_login_wrong_password(self, client, regular_user):
        resp = client.post("/api/v1/auth/login", json={
            "username": "testuser",
            "password": "wrongpassword!!",
        })
        assert resp.status_code == 401

    def test_get_me_authenticated(self, client, user_headers):
        resp = client.get("/api/v1/auth/me", headers=user_headers)
        assert resp.status_code == 200
        assert resp.get_json()["user"]["username"] == "testuser"

    def test_get_me_unauthenticated(self, client):
        resp = client.get("/api/v1/auth/me")
        assert resp.status_code == 401
