import pytest


class TestReports:
    def test_create_report(self, client, user_headers):
        resp = client.post("/api/v1/reports", headers=user_headers, json={
            "title": "Monthly Sales",
            "description": "Sales aggregation by region",
            "query_text": "SELECT region, SUM(amount) FROM sales GROUP BY region",
        })
        assert resp.status_code == 201
        data = resp.get_json()["report"]
        assert data["title"] == "Monthly Sales"
        assert data["status"] == "draft"

    def test_create_report_unauthenticated(self, client):
        resp = client.post("/api/v1/reports", json={
            "title": "Test",
            "query_text": "SELECT 1",
        })
        assert resp.status_code == 401

    def test_list_reports(self, client, user_headers):
        client.post("/api/v1/reports", headers=user_headers, json={
            "title": "Report A",
            "query_text": "SELECT 1",
        })
        client.post("/api/v1/reports", headers=user_headers, json={
            "title": "Report B",
            "query_text": "SELECT 2",
        })

        resp = client.get("/api/v1/reports", headers=user_headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["total"] >= 2

    def test_get_report_detail(self, client, user_headers):
        create_resp = client.post("/api/v1/reports", headers=user_headers, json={
            "title": "Detail Test",
            "query_text": "SELECT id, name FROM users",
        })
        report_id = create_resp.get_json()["report"]["id"]

        resp = client.get(f"/api/v1/reports/{report_id}", headers=user_headers)
        assert resp.status_code == 200
        assert "query_text" in resp.get_json()["report"]

    def test_update_report(self, client, user_headers):
        create_resp = client.post("/api/v1/reports", headers=user_headers, json={
            "title": "Old Title",
            "query_text": "SELECT 1",
        })
        report_id = create_resp.get_json()["report"]["id"]

        resp = client.patch(f"/api/v1/reports/{report_id}", headers=user_headers, json={
            "title": "New Title",
            "status": "published",
        })
        assert resp.status_code == 200
        assert resp.get_json()["report"]["title"] == "New Title"

    def test_delete_report(self, client, user_headers):
        create_resp = client.post("/api/v1/reports", headers=user_headers, json={
            "title": "To Delete",
            "query_text": "SELECT 1",
        })
        report_id = create_resp.get_json()["report"]["id"]

        resp = client.delete(f"/api/v1/reports/{report_id}", headers=user_headers)
        assert resp.status_code == 200

        resp = client.get(f"/api/v1/reports/{report_id}", headers=user_headers)
        assert resp.status_code == 404
