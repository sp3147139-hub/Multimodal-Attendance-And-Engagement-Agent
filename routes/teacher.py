from flask import Blueprint, render_template, request, session, jsonify
from routes.auth import teacher_required
from database.db import SessionLocal
from database.models import User, Student, Classroom, ClassroomSession, AttendanceRecord, EngagementLog

teacher_bp = Blueprint("teacher", __name__, url_prefix="/teacher")

@teacher_bp.route("/dashboard")
@teacher_required
def dashboard():
    teacher_id = session.get("user_id")
    db = SessionLocal()
    try:
        # Teacher's sessions
        sessions = db.query(ClassroomSession).filter_by(teacher_id=teacher_id).order_by(ClassroomSession.start_time.desc()).all()
        total_sessions = len(sessions)
        
        # Enrolled students across teacher's classrooms
        classrooms = db.query(Classroom).all()
        total_students = db.query(Student).filter_by(is_active=True).count()

        # Calculate statistics
        total_present = 0
        total_absent = 0
        eng_scores = []
        att_rates = []

        for s in sessions:
            if s.status == "completed":
                total_present += s.total_present
                absent = max(0, s.total_students_enrolled - s.total_present)
                total_absent += absent
                eng_scores.append(s.avg_engagement_score)
                rate = (s.total_present / max(1, s.total_students_enrolled)) * 100
                att_rates.append(rate)

        avg_attendance = round(sum(att_rates) / max(1, len(att_rates)), 1) if att_rates else 0.0
        avg_engagement = round(sum(eng_scores) / max(1, len(eng_scores)), 1) if eng_scores else 0.0

        # Latest active session
        active_session = db.query(ClassroomSession).filter_by(teacher_id=teacher_id, status="active").first()

        recent_sessions_data = [s.to_dict() for s in sessions[:6]]

        return render_template(
            "teacher/dashboard.html",
            total_students=total_students,
            total_present=total_present,
            total_absent=total_absent,
            avg_attendance=avg_attendance,
            avg_engagement=avg_engagement,
            total_sessions=total_sessions,
            active_session=active_session.to_dict() if active_session else None,
            recent_sessions=recent_sessions_data,
            classrooms=[c.to_dict() for c in classrooms]
        )
    finally:
        db.close()
