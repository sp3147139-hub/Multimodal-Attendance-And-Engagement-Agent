from datetime import datetime, timezone

def utc_now():
    return datetime.now(timezone.utc)

from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey
)
from sqlalchemy.orm import relationship
from werkzeug.security import generate_password_hash, check_password_hash
from database.db import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, index=True, nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    password_hash = Column(String(256), nullable=False)
    role = Column(String(20), default="teacher", nullable=False)  # 'admin' or 'teacher'
    full_name = Column(String(120), nullable=False)
    department = Column(String(100), default="Computer Science & Engineering")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utc_now)

    # Relationships
    sessions = relationship("ClassroomSession", back_populates="teacher", cascade="all, delete-orphan")

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "role": self.role,
            "full_name": self.full_name,
            "department": self.department,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class Classroom(Base):
    __tablename__ = "classrooms"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    code = Column(String(30), unique=True, index=True, nullable=False)
    capacity = Column(Integer, default=40)
    description = Column(Text, default="")
    created_at = Column(DateTime, default=utc_now)

    # Relationships
    students = relationship("Student", back_populates="classroom")
    sessions = relationship("ClassroomSession", back_populates="classroom")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "capacity": self.capacity,
            "description": self.description,
            "student_count": len(self.students) if self.students else 0,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(String(50), unique=True, index=True, nullable=False)
    full_name = Column(String(120), nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    gender = Column(String(20), default="Not specified")
    classroom_id = Column(Integer, ForeignKey("classrooms.id"), nullable=True)
    photo_path = Column(String(256), nullable=True)
    face_encoding_json = Column(Text, nullable=True)
    password_hash = Column(String(256), nullable=True)
    biometric_consent = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utc_now)

    # Relationships
    classroom = relationship("Classroom", back_populates="students")
    attendance_records = relationship("AttendanceRecord", back_populates="student", cascade="all, delete-orphan")

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        if not self.password_hash:
            return False
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "full_name": self.full_name,
            "email": self.email,
            "gender": self.gender,
            "classroom_id": self.classroom_id,
            "classroom_name": self.classroom.name if self.classroom else "Unassigned",
            "photo_path": self.photo_path,
            "biometric_consent": self.biometric_consent,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class ClassroomSession(Base):
    __tablename__ = "classroom_sessions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(150), nullable=False)
    course_code = Column(String(50), nullable=False)
    classroom_id = Column(Integer, ForeignKey("classrooms.id"), nullable=False)
    teacher_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    start_time = Column(DateTime, default=utc_now)
    end_time = Column(DateTime, nullable=True)
    status = Column(String(20), default="active")  # 'active', 'completed', 'scheduled'
    video_source = Column(String(256), nullable=True)
    audio_source = Column(String(256), nullable=True)
    avg_engagement_score = Column(Float, default=0.0)
    total_students_enrolled = Column(Integer, default=0)
    total_present = Column(Integer, default=0)
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=utc_now)

    # Relationships
    classroom = relationship("Classroom", back_populates="sessions")
    teacher = relationship("User", back_populates="sessions")
    attendance_records = relationship("AttendanceRecord", back_populates="session", cascade="all, delete-orphan")
    engagement_logs = relationship("EngagementLog", back_populates="session", cascade="all, delete-orphan")
    audio_logs = relationship("AudioLog", back_populates="session", cascade="all, delete-orphan")
    teaching_suggestions = relationship("TeachingSuggestion", back_populates="session", cascade="all, delete-orphan")

    def to_dict(self):
        duration = None
        if self.start_time and self.end_time:
            duration = int((self.end_time - self.start_time).total_seconds() / 60)
        return {
            "id": self.id,
            "title": self.title,
            "course_code": self.course_code,
            "classroom_id": self.classroom_id,
            "classroom_name": self.classroom.name if self.classroom else "Unknown",
            "teacher_id": self.teacher_id,
            "teacher_name": self.teacher.full_name if self.teacher else "Unknown",
            "start_time": self.start_time.strftime("%Y-%m-%d %H:%M") if self.start_time else None,
            "end_time": self.end_time.strftime("%Y-%m-%d %H:%M") if self.end_time else None,
            "duration_minutes": duration,
            "status": self.status,
            "avg_engagement_score": round(self.avg_engagement_score, 1),
            "total_students_enrolled": self.total_students_enrolled,
            "total_present": self.total_present,
            "attendance_rate": round((self.total_present / max(1, self.total_students_enrolled)) * 100, 1),
            "notes": self.notes
        }


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("classroom_sessions.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    status = Column(String(20), default="Present")  # 'Present', 'Late', 'Absent', 'Excused'
    first_seen_time = Column(DateTime, default=utc_now)
    last_seen_time = Column(DateTime, default=utc_now)
    duration_seconds = Column(Float, default=0.0)
    detection_confidence = Column(Float, default=0.0)
    verification_method = Column(String(50), default="face_sustained")  # 'face_sustained', 'manual_confirmation'
    is_manual_override = Column(Boolean, default=False)
    teacher_notes = Column(Text, default="")
    warning_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=utc_now)

    # Relationships
    session = relationship("ClassroomSession", back_populates="attendance_records")
    student = relationship("Student", back_populates="attendance_records")

    def to_dict(self):
        return {
            "id": self.id,
            "session_id": self.session_id,
            "student_id": self.student_id,
            "student_code": self.student.student_id if self.student else "",
            "student_name": self.student.full_name if self.student else "Unknown",
            "status": self.status,
            "first_seen_time": self.first_seen_time.strftime("%H:%M:%S") if self.first_seen_time else "-",
            "last_seen_time": self.last_seen_time.strftime("%H:%M:%S") if self.last_seen_time else "-",
            "duration_seconds": round(self.duration_seconds, 1),
            "detection_confidence": round(self.detection_confidence * 100, 1),
            "verification_method": self.verification_method,
            "is_manual_override": self.is_manual_override,
            "warning_count": self.warning_count if self.warning_count is not None else 0,
            "teacher_notes": self.teacher_notes
        }


class EngagementLog(Base):
    __tablename__ = "engagement_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("classroom_sessions.id"), nullable=False)
    timestamp_offset = Column(Float, nullable=False)  # seconds from session start
    visual_score = Column(Float, default=0.0)  # 0-100
    audio_score = Column(Float, default=0.0)   # 0-100
    combined_score = Column(Float, default=0.0) # 0-100
    category = Column(String(30), default="Moderate Engagement")
    faces_detected_count = Column(Integer, default=0)
    avg_yaw = Column(Float, default=0.0)
    avg_pitch = Column(Float, default=0.0)
    movement_index = Column(Float, default=0.0)
    inactivity_ratio = Column(Float, default=0.0)
    created_at = Column(DateTime, default=utc_now)

    session = relationship("ClassroomSession", back_populates="engagement_logs")

    def to_dict(self):
        return {
            "id": self.id,
            "session_id": self.session_id,
            "timestamp_offset": round(self.timestamp_offset, 1),
            "visual_score": round(self.visual_score, 1),
            "audio_score": round(self.audio_score, 1),
            "combined_score": round(self.combined_score, 1),
            "category": self.category,
            "faces_detected_count": self.faces_detected_count,
            "avg_yaw": round(self.avg_yaw, 1),
            "avg_pitch": round(self.avg_pitch, 1),
            "movement_index": round(self.movement_index, 2),
            "inactivity_ratio": round(self.inactivity_ratio, 2)
        }


class AudioLog(Base):
    __tablename__ = "audio_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("classroom_sessions.id"), nullable=False)
    timestamp_offset = Column(Float, nullable=False)
    rms_energy = Column(Float, default=0.0)
    zero_crossing_rate = Column(Float, default=0.0)
    voice_activity = Column(Boolean, default=False)
    speech_duration = Column(Float, default=0.0)
    silence_duration = Column(Float, default=0.0)
    interaction_level = Column(String(30), default="Silent")  # 'Silent', 'Teacher Monologue', 'Active Discussion', 'Group Buzz'
    created_at = Column(DateTime, default=utc_now)

    session = relationship("ClassroomSession", back_populates="audio_logs")

    def to_dict(self):
        return {
            "id": self.id,
            "session_id": self.session_id,
            "timestamp_offset": round(self.timestamp_offset, 1),
            "rms_energy": round(self.rms_energy, 4),
            "zero_crossing_rate": round(self.zero_crossing_rate, 4),
            "voice_activity": self.voice_activity,
            "speech_duration": round(self.speech_duration, 1),
            "silence_duration": round(self.silence_duration, 1),
            "interaction_level": self.interaction_level
        }


class TeachingSuggestion(Base):
    __tablename__ = "teaching_suggestions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("classroom_sessions.id"), nullable=False)
    generated_by = Column(String(50), default="local-rule-engine")
    low_engagement_intervals = Column(Text, default="[]")
    overall_feedback = Column(Text, nullable=False)
    actionable_recommendations = Column(Text, default="[]")
    suggested_activities = Column(Text, default="")
    pacing_advice = Column(Text, default="")
    created_at = Column(DateTime, default=utc_now)

    session = relationship("ClassroomSession", back_populates="teaching_suggestions")

    def to_dict(self):
        import json
        return {
            "id": self.id,
            "session_id": self.session_id,
            "generated_by": self.generated_by,
            "low_engagement_intervals": json.loads(self.low_engagement_intervals) if self.low_engagement_intervals else [],
            "overall_feedback": self.overall_feedback,
            "actionable_recommendations": json.loads(self.actionable_recommendations) if self.actionable_recommendations else [],
            "suggested_activities": self.suggested_activities,
            "pacing_advice": self.pacing_advice,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None
        }


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String(60), nullable=False, index=True)  # e.g. login_success, login_failed, attendance_override, admin_action
    actor_id = Column(Integer, nullable=True)
    actor_username = Column(String(120), default="system")
    actor_role = Column(String(30), default="system")
    target_type = Column(String(50), nullable=True)
    target_id = Column(Integer, nullable=True)
    details = Column(Text, default="")
    ip_address = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=utc_now, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "event_type": self.event_type,
            "actor_id": self.actor_id,
            "actor_username": self.actor_username,
            "actor_role": self.actor_role,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "details": self.details,
            "ip_address": self.ip_address or "-",
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None
        }
