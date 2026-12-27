"""Regression tests for the lost path on Vercel's catch-all rewrite."""
import os
import unittest

os.environ["TESTING"] = "1"
from fastapi.testclient import TestClient
from main import app


class VercelRouteDispatchTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health_rewrite_returns_json(self):
        for path in ("/health", "/api/health"):
            for entry in ("/", "/api/index.py"):
                with self.subTest(path=path, entry=entry):
                    r = self.client.get(entry, params={"__churniq_path": path})
                    self.assertEqual(r.status_code, 200)
                    self.assertIn("application/json", r.headers["content-type"])
                    self.assertEqual(r.json()["status"], "healthy")

    def test_customer_query_preserved(self):
        r = self.client.get("/api/index.py", params={"__churniq_path": "/customers", "limit": 1})
        self.assertEqual(r.status_code, 200)
        self.assertIn("application/json", r.headers["content-type"])
        self.assertEqual(r.json(), self.client.get("/customers", params={"limit": 1}).json())

    def test_openapi_rewrite(self):
        r = self.client.get("/api/index.py", params={"__churniq_path": "/openapi.json"})
        self.assertIn("/health", r.json()["paths"])

    def test_post_route_not_misdirected_to_predict(self):
        r = self.client.post("/api/index.py", params={"__churniq_path": "/events/ingest"}, json={})
        self.assertEqual(r.status_code, 422)
        detail = r.json().get("validation_errors", [])
        self.assertTrue(any("event_type" in x.get("loc", []) for x in detail))

    def test_dashboard_still_html(self):
        r = self.client.get("/api/index.py", params={"__churniq_path": "/"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/html", r.headers["content-type"])

    def test_unknown_path_is_not_dashboard(self):
        r = self.client.get("/api/index.py", params={"__churniq_path": "/not-a-real-api"})
        self.assertEqual(r.status_code, 404)
        self.assertIn("application/json", r.headers["content-type"])
