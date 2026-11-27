import unittest
import time
from utils.video_utils import VideoStreamProcessor
from services.attendance_service import AttendanceService
from database.db import init_db
from database.models import AttendanceRecord, Student, ClassroomSession, Classroom
from database.db import SessionLocal

class TestAttentionWarnings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Ensure DB schema is up to date
        init_db()
        # create a test classroom, session, student and attendance record
        import uuid
        db = SessionLocal()
        unique_id = str(uuid.uuid4())[:8]
        cls.classroom = Classroom(name=f'TestRoom_{unique_id}', code=f'TR_{unique_id}')
        db.add(cls.classroom)
        db.flush()
        cls.student = Student(student_id=f'S_{unique_id}', full_name='Test Student', email=f'test_{unique_id}@example.com', classroom_id=cls.classroom.id)
        db.add(cls.student)
        db.flush()
        cls.session = ClassroomSession(title='Test Session', course_code='CS101', classroom_id=cls.classroom.id, teacher_id=1)
        db.add(cls.session)
        db.flush()
        # attendance record for student
        rec = AttendanceRecord(session_id=cls.session.id, student_id=cls.student.id, status='Present')
        db.add(rec)
        db.commit()
        db.close()
        cls.session_id = cls.session.id
        cls.student_id = cls.student.id

    def setUp(self):
        self.processor = VideoStreamProcessor(session_id=self.session_id)
        # Mock a detection and track matching the student
        self.detections = [{
            "center": (100, 100),
            "box": (60, 60, 80, 80),
            "confidence": 0.95,
        }]
        # Update tracker so we have a track with matched_student_id
        tracks = self.processor.tracker.update(self.detections, current_time=time.time())
        # manually bind the student
        for trk in tracks:
            trk.matched_student_id = self.student_id
        self.tracks = tracks
        # Create a frame (black image)
        import numpy as np, cv2
        self.frame = np.zeros((480, 640, 3), dtype=np.uint8)

    def test_warning_increment_and_removal(self):
        # Simulate sustained looking away frames across three warning intervals
        sim_time = 100.0
        self.processor.pose_estimator.estimate_pose = lambda d: {
            "yaw": 35.0,
            "pitch": 0.0,
            "roll": 0.0,
            "orientation_label": "Not Attentive"
        }

        # Frame 1 at t=100.0: looking away starts
        self.frame = self.processor.draw_annotations(self.frame, self.tracks, self.detections, sim_time)

        # 3 warning events spaced out past the 1.0s sustained threshold & 2.5s cooldown
        for warn_idx in range(3):
            sim_time += 3.0  # +3 seconds each cycle
            self.frame = self.processor.draw_annotations(self.frame, self.tracks, self.detections, sim_time)

        # After 3 warnings, the attendance record should be marked Absent and auto-removed
        db = SessionLocal()
        rec = db.query(AttendanceRecord).filter_by(session_id=self.session_id, student_id=self.student_id).first()
        self.assertEqual(rec.status, 'Absent')
        self.assertGreaterEqual(rec.warning_count, 3)
        self.assertTrue(rec.is_manual_override)
        self.assertIn("Auto‑removed", rec.teacher_notes)
        db.close()

    def test_student_identity_verifier(self):
        """Tests student identity verification via biometric feature matching."""
        from ai_engine.identity_verification import StudentIdentityVerifier
        import numpy as np

        verifier = StudentIdentityVerifier(match_threshold=0.50)
        # Create dummy face crop
        face_a = np.full((120, 120, 3), 128, dtype=np.uint8)
        feat_a = verifier.extract_features(face_a)
        self.assertIsNotNone(feat_a)
        self.assertIn("hist", feat_a)

        # Self-match similarity must be high
        sim_self = verifier.compare_faces(feat_a, feat_a)
        self.assertGreaterEqual(sim_self, 0.90)

    def test_audio_spectral_validation(self):
        """Tests spectral validation rejecting ambient noise from true speech."""
        from ai_engine.audio_processing import AudioProcessor
        import numpy as np

        proc = AudioProcessor(sample_rate=16000)
        t = np.linspace(0, 1, 16000)
        # Low-frequency 60Hz hum (HVAC/electrical)
        hvac_hum = 0.08 * np.sin(2 * np.pi * 60 * t)
        metrics = proc.analyze_chunk(hvac_hum)
        self.assertIn(metrics["interaction_level"], ["Ambient Noise", "Silent"])
        self.assertIn("speech_band_ratio", metrics)
        self.assertIn("spectral_centroid", metrics)

if __name__ == '__main__':
    unittest.main()
