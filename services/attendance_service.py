from datetime import datetime, timedelta
from database.db import SessionLocal
from database.models import AttendanceRecord, Student, ClassroomSession
from ai_engine.face_detection import FaceDetector
from ai_engine.face_tracking import ParticipantTracker
from services.audit_service import AuditService

class AttendanceService:
    def __init__(self):
        self.detector = FaceDetector()
        self.tracker = ParticipantTracker()

    def get_session_attendance(self, session_id):
        """Retrieves all attendance records for a given session."""
        db = SessionLocal()
        try:
            records = db.query(AttendanceRecord).filter_by(session_id=session_id).all()
            return [r.to_dict() for r in records]
        finally:
            db.close()

    def increment_warning(self, session_id, student_id):
        """Increment warning_count for a student in a session.
        Returns True on success, False if the record does not exist.
        """
        db = SessionLocal()
        try:
            record = db.query(AttendanceRecord).filter_by(session_id=session_id, student_id=student_id).first()
            if not record:
                return False
            # Ensure warning_count column exists (default 0)
            record.warning_count = (record.warning_count or 0) + 1
            db.commit()
            return True
        finally:
            db.close()

    def remove_student(self, session_id, student_id):
        """Mark a student as absent after exceeding max warnings.
        Also sets a teacher note indicating auto‑removal and updates session total_present.
        """
        db = SessionLocal()
        try:
            record = db.query(AttendanceRecord).filter_by(session_id=session_id, student_id=student_id).first()
            if not record:
                return False
            record.status = "Absent"
            record.is_manual_override = True
            note = "Auto‑removed: Exceeded 3 warnings (Not Attentive / Prohibited Object)"
            if record.teacher_notes:
                if note not in record.teacher_notes:
                    record.teacher_notes = f"{record.teacher_notes} | {note}"
            else:
                record.teacher_notes = note

            # Update session total present count
            session = db.query(ClassroomSession).filter_by(id=session_id).first()
            if session:
                present_count = db.query(AttendanceRecord).filter(
                    AttendanceRecord.session_id == session.id,
                    AttendanceRecord.status.in_(["Present", "Late"])
                ).count()
                session.total_present = present_count

            db.commit()
            AuditService.log_event(
                event_type="attendance_auto_remove",
                actor_username="ai_monitor",
                actor_role="system",
                target_type="attendance_record",
                target_id=record.id,
                details=f"Session {session_id}, Student {student_id} auto-removed and marked Absent after 3 warnings",
            )
            return True
        finally:
            db.close()

    def update_attendance_status(
        self,
        record_id,
        new_status,
        notes=None,
        actor_id=None,
        actor_username="teacher",
        actor_role="teacher",
        ip_address=None,
    ):
        """Allows teachers to manually correct attendance status."""
        db = SessionLocal()
        try:
            record = db.query(AttendanceRecord).filter_by(id=record_id).first()
            if not record:
                return False, "Record not found"

            valid_statuses = ["Present", "Late", "Absent", "Excused"]
            if new_status not in valid_statuses:
                return False, f"Invalid status. Must be one of {valid_statuses}"

            old_status = record.status
            record.status = new_status
            record.is_manual_override = True
            if notes is not None:
                record.teacher_notes = notes

            # Update session total present count
            session = db.query(ClassroomSession).filter_by(id=record.session_id).first()
            if session:
                present_count = db.query(AttendanceRecord).filter(
                    AttendanceRecord.session_id == session.id,
                    AttendanceRecord.status.in_(["Present", "Late"])
                ).count()
                session.total_present = present_count

            db.commit()
            AuditService.log_event(
                event_type="attendance_override",
                actor_id=actor_id,
                actor_username=actor_username,
                actor_role=actor_role,
                target_type="attendance_record",
                target_id=record.id,
                details=f"Session {record.session_id}, Student {record.student_id}: {old_status} -> {new_status} (Notes: {notes or ''})",
                ip_address=ip_address,
            )
            return True, "Attendance updated successfully"
        finally:
            db.close()

    def mark_sustained_attendance(self, session_id, student_id, first_seen, last_seen, confidence=0.85, method="face_sustained"):
        """
        Marks or updates an attendance record based on sustained presence.
        Prevents duplicate records.
        """
        db = SessionLocal()
        try:
            record = db.query(AttendanceRecord).filter_by(
                session_id=session_id,
                student_id=student_id
            ).first()

            session = db.query(ClassroomSession).filter_by(id=session_id).first()
            if not session:
                return None

            duration = (last_seen - first_seen).total_seconds() if (last_seen and first_seen) else 0.0

            # Determine status based on arrival relative to session start
            status = "Present"
            if session.start_time and first_seen:
                delay_minutes = (first_seen - session.start_time).total_seconds() / 60.0
                if delay_minutes > 15.0:
                    status = "Late"

            if record:
                # Update existing record if not manually locked
                if not record.is_manual_override:
                    record.last_seen_time = last_seen
                    record.duration_seconds = max(record.duration_seconds, duration)
                    record.detection_confidence = max(record.detection_confidence, confidence)
                    if record.status == "Absent":
                        record.status = status
            else:
                record = AttendanceRecord(
                    session_id=session_id,
                    student_id=student_id,
                    status=status,
                    first_seen_time=first_seen,
                    last_seen_time=last_seen,
                    duration_seconds=duration,
                    detection_confidence=confidence,
                    verification_method=method,
                    is_manual_override=False,
                    teacher_notes="Automatically verified via sustained presence"
                )
                db.add(record)

            # Update session total present
            present_count = db.query(AttendanceRecord).filter(
                AttendanceRecord.session_id == session_id,
                AttendanceRecord.status.in_(["Present", "Late"])
            ).count()
            session.total_present = present_count

            db.commit()
            return record.to_dict()
        finally:
            db.close()

    def initialize_session_roster(self, session_id):
        """
        Populates attendance table with enrolled students marked Absent by default,
        ready for live or video automated detection to flip them to Present/Late.
        """
        db = SessionLocal()
        try:
            session = db.query(ClassroomSession).filter_by(id=session_id).first()
            if not session or not session.classroom_id:
                return

            students = db.query(Student).filter_by(classroom_id=session.classroom_id, is_active=True).all()
            session.total_students_enrolled = len(students)

            for s in students:
                existing = db.query(AttendanceRecord).filter_by(session_id=session_id, student_id=s.id).first()
                if not existing:
                    rec = AttendanceRecord(
                        session_id=session_id,
                        student_id=s.id,
                        status="Absent",
                        first_seen_time=None,
                        last_seen_time=None,
                        duration_seconds=0.0,
                        detection_confidence=0.0,
                        verification_method="unassigned_tracker",
                        is_manual_override=False,
                        teacher_notes="Not yet detected in session"
                    )
                    db.add(rec)
            db.commit()
        finally:
            db.close()
