import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import database
from app.main import app


class TestKernelGuardAPI(unittest.TestCase):

    API_KEY = "test-secret"

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.db_path = Path(self.temp_dir.name) / "test.db"

        self.db_patcher = patch.object(
            database,
            "DB_PATH",
            self.db_path
        )
        self.db_patcher.start()

        self.env_patcher = patch.dict(
            os.environ,
            {"KERNELGUARD_API_KEY": self.API_KEY}
        )
        self.env_patcher.start()

        self.client = TestClient(app)
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)

        self.env_patcher.stop()
        self.db_patcher.stop()

        self.temp_dir.cleanup()

    def auth_headers(self):
        return {"X-API-Key": self.API_KEY}

    def sample_event(self):
        return {
            "event_type": "process_exec",
            "pid": 1201,
            "ppid": 1000,
            "uid": 1000,
            "comm": "python3",
            "details": "python3 worker.py",
            "source": "test"
        }

    def test_health_endpoint(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_event_ingestion_without_api_key(self):
        response = self.client.post(
            "/api/v1/events",
            json=self.sample_event()
        )

        self.assertEqual(response.status_code, 401)

    def test_event_ingestion_with_wrong_api_key(self):
        response = self.client.post(
            "/api/v1/events",
            json=self.sample_event(),
            headers={"X-API-Key": "wrong-key"}
        )

        self.assertEqual(response.status_code, 401)

    def test_event_ingestion_success(self):
        response = self.client.post(
            "/api/v1/events",
            json=self.sample_event(),
            headers=self.auth_headers()
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertTrue(data["accepted"])
        self.assertGreater(data["event_id"], 0)

    def test_invalid_event_type(self):
        event = self.sample_event()
        event["event_type"] = "invalid_event"

        response = self.client.post(
            "/api/v1/events",
            json=event,
            headers=self.auth_headers()
        )

        self.assertEqual(response.status_code, 422)

    def test_events_list_and_event_detail(self):
        create_response = self.client.post(
            "/api/v1/events",
            json=self.sample_event(),
            headers=self.auth_headers()
        )

        event_id = create_response.json()["event_id"]

        list_response = self.client.get("/api/v1/events")

        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(len(list_response.json()), 1)

        detail_response = self.client.get(
            f"/api/v1/events/{event_id}"
        )

        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(
            detail_response.json()["event"]["id"],
            event_id
        )

    def test_unknown_event_returns_404(self):
        response = self.client.get("/api/v1/events/999999")

        self.assertEqual(response.status_code, 404)

    def test_dashboard_stats_and_analytics(self):
        self.client.post(
            "/api/v1/events",
            json=self.sample_event(),
            headers=self.auth_headers()
        )

        stats_response = self.client.get("/api/v1/stats")
        analytics_response = self.client.get("/api/v1/analytics")

        self.assertEqual(stats_response.status_code, 200)
        self.assertEqual(
            stats_response.json()["total_events"],
            1
        )

        self.assertEqual(analytics_response.status_code, 200)
        self.assertEqual(
            analytics_response.json()["total_events"],
            1
        )

    def test_batch_limit_exceeded(self):
        events = [self.sample_event() for _ in range(201)]

        response = self.client.post(
            "/api/v1/events/batch",
            json=events,
            headers=self.auth_headers()
        )

        self.assertEqual(response.status_code, 413)

    def test_alert_acknowledgement(self):
        with database.connect() as db:
            cursor = db.execute(
                """
                INSERT INTO alerts(
                    event_id,
                    timestamp,
                    severity,
                    rule_name,
                    description,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    None,
                    "2026-12-24T10:00:00+00:00",
                    "high",
                    "TEST_RULE",
                    "Test alert",
                    "open"
                )
            )

            alert_id = cursor.lastrowid
            db.commit()

        response = self.client.patch(
            f"/api/v1/alerts/{alert_id}/acknowledge",
            headers=self.auth_headers()
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["status"],
            "acknowledged"
        )

    def test_alert_acknowledgement_requires_api_key(self):
        response = self.client.patch(
            "/api/v1/alerts/1/acknowledge"
        )

        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
