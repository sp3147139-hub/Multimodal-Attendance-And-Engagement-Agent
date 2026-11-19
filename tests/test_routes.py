import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import unittest
from app import create_app
from database.seed import seed_database

class TestAllRoutes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        seed_database()
        cls.app = create_app()
        cls.client = cls.app.test_client()

    def test_routes_as_teacher(self):
        # Log in as teacher
        res = self.client.post("/login", data={"username": "teacher", "password": "Teacher@123"}, follow_redirects=True)
        self.assertEqual(res.status_code, 200)

        routes_to_test = [
            "/teacher/dashboard",
            "/sessions/",
            "/attendance/monitor/1",
            "/attendance/live/1",
            "/analytics/engagement/1",
            "/analytics/audio/1",
            "/ai/suggestions/1",
            "/reports/",
            "/students/"
        ]

        for route in routes_to_test:
            with self.subTest(route=route):
                r = self.client.get(route)
                self.assertEqual(r.status_code, 200, f"Route {route} returned status {r.status_code}")

    def test_routes_as_admin(self):
        # Log in as admin
        self.client.get("/logout")
        res = self.client.post("/login", data={"username": "admin", "password": "Admin@123"}, follow_redirects=True)
        self.assertEqual(res.status_code, 200)

        routes_to_test = [
            "/admin/dashboard",
            "/admin/teachers",
            "/admin/classrooms",
            "/students/"
        ]

        for route in routes_to_test:
            with self.subTest(route=route):
                r = self.client.get(route)
                self.assertEqual(r.status_code, 200, f"Route {route} returned status {r.status_code}")

if __name__ == "__main__":
    unittest.main()
