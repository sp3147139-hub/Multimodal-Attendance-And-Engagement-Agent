import io
import sys
import time
import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import unittest
from app import create_app
from config import Config
from database.db import SessionLocal, init_db
from database.models import AuditLog, AttendanceRecord
from database.seed import seed_database
from utils.file_utils import allowed_file, validate_uploaded_file
from werkzeug.datastructures import FileStorage


class TestSecurityAndAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        seed_database()
        cls.app = create_app()
        cls.app.config["TESTING"] = True

    def setUp(self):
        self.client = self.app.test_client()

    def _login(self, username, password):
        return self.client.post(
            "/login",
            data={"username": username, "password": password},
            follow_redirects=False,
        )

    def test_01_unauthorized_access_blocked(self):
        """Unauthenticated requests to protected routes must redirect to /login."""
        protected_routes = [
            "/admin/dashboard",
            "/admin/audit-logs",
            "/admin/api/audit-logs",
            "/teacher/dashboard",
            "/sessions/",
            "/attendance/monitor/1",
            "/analytics/evaluation",
            "/analytics/api/evaluation",
            "/students/portal",
        ]
        for route in protected_routes:
            with self.subTest(route=route):
                resp = self.client.get(route, follow_redirects=False)
                self.assertIn(resp.status_code, (301, 302), f"Route {route} allowed unauthenticated access!")
                self.assertIn("/login", resp.headers.get("Location", ""))

        # Unauthenticated POST to override API must not succeed
        resp_post = self.client.post(
            "/attendance/api/override",
            json={"record_id": 1, "status": "Present"},
            follow_redirects=False,
        )
        self.assertIn(resp_post.status_code, (301, 302, 401, 403))

    def test_02_role_based_permissions_student(self):
        """Students must be blocked from teacher and admin routes."""
        self._login("STU-001", "Student@123")

        # Allowed for student
        r_portal = self.client.get("/students/portal")
        self.assertEqual(r_portal.status_code, 200)

        # Forbidden for student (must redirect away, not return 200)
        forbidden_get = [
            "/admin/dashboard",
            "/admin/audit-logs",
            "/teacher/dashboard",
            "/sessions/",
            "/attendance/monitor/1",
            "/analytics/evaluation",
            "/students/",
        ]
        for route in forbidden_get:
            with self.subTest(route=route):
                resp = self.client.get(route, follow_redirects=False)
                self.assertNotEqual(resp.status_code, 200, f"Student accessed forbidden route {route}")

        # Student cannot override attendance or delete students
        r_override = self.client.post(
            "/attendance/api/override",
            json={"record_id": 1, "status": "Present"},
            follow_redirects=False,
        )
        self.assertNotEqual(r_override.status_code, 200)

        r_del = self.client.post("/students/1/delete", follow_redirects=False)
        self.assertNotEqual(r_del.status_code, 200)

    def test_03_role_based_permissions_teacher_vs_admin(self):
        """Teachers can access evaluation & attendance, but not admin-only endpoints."""
        self._login("teacher", "Teacher@123")

        self.assertEqual(self.client.get("/teacher/dashboard").status_code, 200)
        self.assertEqual(self.client.get("/analytics/evaluation").status_code, 200)

        admin_only = [
            "/admin/dashboard",
            "/admin/teachers",
            "/admin/classrooms",
            "/admin/audit-logs",
            "/admin/api/audit-logs",
        ]
        for route in admin_only:
            with self.subTest(route=route):
                resp = self.client.get(route, follow_redirects=False)
                self.assertNotEqual(resp.status_code, 200, f"Teacher accessed admin route {route}")

        # Admin can access audit logs & dashboard
        self.client.get("/logout")
        self._login("admin", "Admin@123")
        self.assertEqual(self.client.get("/admin/dashboard").status_code, 200)
        self.assertEqual(self.client.get("/admin/audit-logs").status_code, 200)

    def test_04_session_expiry_enforced(self):
        """Idle sessions older than PERMANENT_SESSION_LIFETIME must expire and redirect to login."""
        self._login("teacher", "Teacher@123")
        # Verify active session works
        self.assertEqual(self.client.get("/teacher/dashboard").status_code, 200)

        # Simulate idle timeout exceeding 30 minutes
        with self.client.session_transaction() as sess:
            sess["last_activity"] = time.time() - 3600

        resp = self.client.get("/teacher/dashboard", follow_redirects=False)
        self.assertIn(resp.status_code, (301, 302))
        self.assertIn("/login", resp.headers.get("Location", ""))

        # API route should return 401 when expired
        self._login("teacher", "Teacher@123")
        with self.client.session_transaction() as sess:
            sess["last_activity"] = time.time() - 3600
        resp_api = self.client.get("/analytics/api/evaluation", follow_redirects=False)
        self.assertEqual(resp_api.status_code, 401)

    def test_05_file_upload_validation(self):
        """Disallowed extensions and path traversal filenames must be rejected."""
        self.assertTrue(allowed_file("lecture.mp4", Config.ALLOWED_VIDEO_EXTENSIONS))
        self.assertTrue(allowed_file("avatar.PNG", Config.ALLOWED_IMAGE_EXTENSIONS))
        self.assertFalse(allowed_file("exploit.py", Config.ALLOWED_VIDEO_EXTENSIONS))
        self.assertFalse(allowed_file("shell.exe", Config.ALLOWED_IMAGE_EXTENSIONS))
        self.assertFalse(allowed_file("../../evil.png", Config.ALLOWED_IMAGE_EXTENSIONS))
        self.assertFalse(allowed_file("noextension", Config.ALLOWED_IMAGE_EXTENSIONS))

        bad_file = FileStorage(stream=io.BytesIO(b"print('hack')"), filename="payload.py")
        ok, err = validate_uploaded_file(bad_file, Config.ALLOWED_VIDEO_EXTENSIONS)
        self.assertFalse(ok)
        self.assertIn("Unsupported file type", err)

        # End-to-end upload rejection on /sessions/1/upload
        self._login("teacher", "Teacher@123")
        resp = self.client.post(
            "/sessions/1/upload",
            data={"video_file": (io.BytesIO(b"malicious"), "malware.exe")},
            content_type="multipart/form-data",
            follow_redirects=False,
        )
        self.assertEqual(resp.status_code, 400)

        # End-to-end upload rejection on /register
        self.client.get("/logout")
        uid = str(uuid.uuid4())[:6]
        resp_reg = self.client.post(
            "/register",
            data={
                "student_id": f"SEC-{uid}",
                "full_name": "Security Tester",
                "email": f"sec_{uid}@test.edu",
                "password": "Password123",
                "confirm_password": "Password123",
                "photo": (io.BytesIO(b"<?php echo 1; ?>"), "shell.php"),
            },
            content_type="multipart/form-data",
            follow_redirects=False,
        )
        self.assertEqual(resp_reg.status_code, 400)

    def test_06_database_audit_logs_and_model_evaluation(self):
        """Verify login failures, attendance overrides, and model evaluation metrics are recorded."""
        # Trigger failed login
        self._login("nonexistent_user", "WrongPass123")

        # Trigger teacher login + attendance override
        self._login("teacher", "Teacher@123")
        db = SessionLocal()
        try:
            rec = db.query(AttendanceRecord).first()
            rec_id = rec.id if rec else None
        finally:
            db.close()

        if rec_id:
            resp_ov = self.client.post(
                "/attendance/api/override",
                json={"record_id": rec_id, "status": "Present", "notes": "Security test override"},
            )
            self.assertEqual(resp_ov.status_code, 200)

        # Verify audit logs exist in DB
        db = SessionLocal()
        try:
            failed_logs = db.query(AuditLog).filter_by(event_type="login_failed").count()
            success_logs = db.query(AuditLog).filter_by(event_type="login_success").count()
            self.assertGreater(failed_logs, 0)
            self.assertGreater(success_logs, 0)
            if rec_id:
                override_logs = db.query(AuditLog).filter_by(event_type="attendance_override").count()
                self.assertGreater(override_logs, 0)
        finally:
            db.close()

        # Verify Model Evaluation API returns confusion matrices & F1 scores
        resp_eval = self.client.get("/analytics/api/evaluation")
        self.assertEqual(resp_eval.status_code, 200)
        payload = resp_eval.get_json()
        self.assertIn("vision", payload)
        self.assertIn("audio", payload)
        for key in ("accuracy", "precision", "recall", "f1_score", "confusion_matrix"):
            self.assertIn(key, payload["vision"])
            self.assertIn(key, payload["audio"])


if __name__ == "__main__":
    unittest.main()
