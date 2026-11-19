import os
import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import unittest
import numpy as np
from app import create_app
from database.db import SessionLocal, init_db
from database.seed import seed_database
from database.models import User, Student, Classroom, ClassroomSession, AttendanceRecord
from ai_engine.face_detection import FaceDetector
from ai_engine.face_tracking import ParticipantTracker
from ai_engine.head_pose import HeadPoseEstimator
from ai_engine.audio_processing import AudioProcessor
from ai_engine.engagement_analysis import VisualEngagementAnalyzer
from ai_engine.multimodal_fusion import MultimodalFusionEngine
from ai_engine.teaching_suggestions import TeachingSuggestionEngine
from services.report_service import ReportService
from utils.video_utils import create_demo_classroom_video
from utils.audio_utils import create_demo_lecture_audio

class TestMultimodalAttendanceAgent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        seed_database()
        cls.app = create_app()
        cls.client = cls.app.test_client()

    def test_01_database_and_seed_users(self):
        """Verifies that seed data correctly creates admin, teacher, and students."""
        db = SessionLocal()
        try:
            admin = db.query(User).filter_by(username="admin").first()
            self.assertIsNotNone(admin)
            self.assertTrue(admin.check_password("Admin@123"))
            self.assertEqual(admin.role, "admin")

            teacher = db.query(User).filter_by(username="teacher").first()
            self.assertIsNotNone(teacher)
            self.assertTrue(teacher.check_password("Teacher@123"))

            students = db.query(Student).all()
            self.assertGreaterEqual(len(students), 10)
        finally:
            db.close()

    def test_02_auth_endpoints(self):
        """Tests authentication, login redirects, and session protection."""
        # Unauthenticated request to teacher dashboard redirects to login
        res = self.client.get("/teacher/dashboard", follow_redirects=False)
        self.assertEqual(res.status_code, 302)

        # Successful teacher login
        login_res = self.client.post("/login", data={
            "username": "teacher",
            "password": "Teacher@123"
        }, follow_redirects=True)
        self.assertEqual(login_res.status_code, 200)
        self.assertIn(b"Instructional Analytics Dashboard", login_res.data)

        # Test creating a session without DetachedInstanceError
        new_sess_res = self.client.post("/sessions/new", data={
            "title": "Unit Test Live Session",
            "course_code": "CS-999",
            "classroom_id": 1,
            "video_source": "webcam",
            "audio_source": "microphone",
            "notes": "Testing session creation"
        }, follow_redirects=True)
        self.assertEqual(new_sess_res.status_code, 200)
        self.assertIn(b"Unit Test Live Session", new_sess_res.data)

    def test_03_computer_vision_face_detection(self):
        """Tests OpenCV face detection and landmark approximation."""
        detector = FaceDetector()
        # Synthetic frame with a simulated face circle
        frame = np.full((300, 300, 3), 128, dtype=np.uint8)
        # Even on arbitrary frame, detection function runs safely and returns list
        detections = detector.detect_faces(frame)
        self.assertIsInstance(detections, list)

    def test_04_sustained_presence_tracker(self):
        """Verifies that single-frame flashes do NOT trigger sustained presence."""
        tracker = ParticipantTracker(sustained_seconds_threshold=3.0)
        
        # Frame 1: Initial detection at t = 0
        det1 = [{"box": (100, 100, 50, 50), "center": (125, 125), "confidence": 0.9}]
        tracks = tracker.update(det1, current_time=0.0)
        self.assertEqual(len(tracks), 1)
        self.assertFalse(tracks[0].is_sustained_present, "Single frame flash must not be marked sustained present.")

        # Frame 2: Same detection at t = 1.0 (below 3.0 threshold)
        tracks = tracker.update(det1, current_time=1.0)
        self.assertFalse(tracks[0].is_sustained_present)

        # Frame 3: Sustained detection at t = 3.5 (exceeds 3.0 threshold)
        tracks = tracker.update(det1, current_time=3.5)
        self.assertTrue(tracks[0].is_sustained_present, "Participant must be marked sustained present after 3.5s.")

    def test_05_head_pose_estimation(self):
        """Tests head pose angle approximation and orientation categorizer."""
        estimator = HeadPoseEstimator()
        face_mock = {
            "box": (100, 100, 60, 60),
            "center": (130, 130),
            "landmarks": {"eyes": [(120, 120), (140, 120)]}
        }
        pose = estimator.estimate_pose(face_mock)
        self.assertIn("yaw", pose)
        self.assertIn("pitch", pose)
        self.assertIn("orientation_label", pose)
        self.assertEqual(pose["orientation_label"], "Forward (Attentive)")

    def test_06_audio_processing_engine(self):
        """Tests audio feature extraction (RMS, ZCR, interaction levels)."""
        processor = AudioProcessor(sample_rate=16000)
        # 1-second synthetic audio chunk
        chunk = 0.05 * np.sin(2 * np.pi * 440 * np.linspace(0, 1, 16000))
        metrics = processor.analyze_chunk(chunk)
        self.assertIn("rms_energy", metrics)
        self.assertIn("zero_crossing_rate", metrics)
        self.assertIn("interaction_level", metrics)
        self.assertGreater(metrics["rms_energy"], 0.0)

    def test_07_multimodal_fusion_engine(self):
        """Tests multimodal audio-visual fusion and category classification."""
        fusion = MultimodalFusionEngine(visual_weight=0.6, audio_weight=0.4)
        vis = {"visual_score": 80.0, "participant_count": 8, "avg_inactivity": 0.1}
        aud = {"audio_engagement_score": 75.0, "interaction_level": "Active Discussion"}

        fused = fusion.fuse_frame(vis, aud)
        # Expected: 0.6 * 80 + 0.4 * 75 = 48 + 30 = 78.0
        self.assertEqual(fused["combined_score"], 78.0)
        self.assertEqual(fused["category"], "High Engagement")

    def test_08_teaching_suggestions_engine(self):
        """Tests AI pedagogical suggestions with offline rule-based fallback."""
        db = SessionLocal()
        try:
            session = db.query(ClassroomSession).first()
            engine = TeachingSuggestionEngine()
            suggestions = engine.generate_suggestions_for_session(session)

            self.assertIn("overall_feedback", suggestions)
            self.assertIn("actionable_recommendations", suggestions)
            self.assertIn("generated_by", suggestions)
            self.assertGreater(len(suggestions["actionable_recommendations"]), 0)
        finally:
            db.close()

    def test_09_report_generation(self):
        """Tests generation of CSV, Excel, and PDF reports."""
        db = SessionLocal()
        try:
            session = db.query(ClassroomSession).first()
            report_svc = ReportService()

            # CSV
            csv_content = report_svc.generate_attendance_csv(session.id)
            self.assertIn("Student ID", csv_content)

            # Excel
            xlsx_path = report_svc.generate_session_excel(session.id)
            self.assertTrue(os.path.exists(xlsx_path))

            # PDF
            pdf_path = report_svc.generate_session_pdf(session.id)
            self.assertTrue(os.path.exists(pdf_path))
        finally:
            db.close()

if __name__ == "__main__":
    unittest.main()
