from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, session
from routes.auth import login_required, student_required, teacher_required
from services.student_service import StudentService
from services.audit_service import AuditService
from utils.file_utils import save_uploaded_file, allowed_file, validate_uploaded_file
from database.db import SessionLocal
from database.models import Student, AttendanceRecord, ClassroomSession
from config import Config

students_bp = Blueprint("students", __name__, url_prefix="/students")
student_service = StudentService()

@students_bp.route("/portal")
@student_required
def student_portal():
    student_id = session.get("user_id")
    db = SessionLocal()
    try:
        student = db.query(Student).filter_by(id=student_id).first()
        if not student:
            flash("Student profile not found.", "danger")
            return redirect(url_for("auth.logout"))

        # Fetch all attendance records for this student
        records = db.query(AttendanceRecord).filter_by(student_id=student.id).order_by(AttendanceRecord.created_at.desc()).all()
        
        total_sessions = len(records)
        present_count = sum(1 for r in records if r.status in ["Present", "Late"])
        absent_count = sum(1 for r in records if r.status == "Absent")
        total_warnings = sum(r.warning_count or 0 for r in records)
        att_rate = round((present_count / max(1, total_sessions)) * 100, 1) if total_sessions > 0 else 100.0

        records_data = []
        for r in records:
            sess = r.session
            conf_val = r.detection_confidence or 0.0
            if conf_val <= 1.0:
                conf_pct = round(conf_val * 100, 1)
            else:
                conf_pct = round(conf_val, 1)
            records_data.append({
                "session_id": r.session_id,
                "session_title": (sess.title if sess and sess.title else f"Classroom Session #{r.session_id}"),
                "course_code": (sess.course_code if sess and sess.course_code else "CS-999"),
                "date": sess.start_time.strftime("%b %d, %Y") if (sess and sess.start_time) else (r.created_at.strftime("%b %d, %Y") if r.created_at else "-"),
                "status": r.status,
                "duration_min": round((r.duration_seconds or 0.0) / 60, 1),
                "confidence": conf_pct,
                "warning_count": r.warning_count or 0,
                "notes": r.teacher_notes or "Regular attendance"
            })

        return render_template(
            "student_portal.html",
            student=student.to_dict(),
            total_sessions=total_sessions,
            present_count=present_count,
            absent_count=absent_count,
            total_warnings=total_warnings,
            attendance_rate=att_rate,
            records=records_data
        )
    finally:
        db.close()

@students_bp.route("/")
@teacher_required
def index():
    classroom_id = request.args.get("classroom_id", type=int)
    search = request.args.get("search", "").strip()
    
    students = student_service.get_all_students(classroom_id=classroom_id, search=search)
    classrooms = student_service.get_all_classrooms()
    
    return render_template(
        "admin/students.html",
        students=students,
        classrooms=classrooms,
        selected_classroom=classroom_id,
        search_query=search
    )

@students_bp.route("/add", methods=["POST"])
@teacher_required
def add_student():
    student_id = request.form.get("student_id", "").strip()
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip()
    gender = request.form.get("gender", "Not specified")
    classroom_id = request.form.get("classroom_id", type=int)
    biometric_consent = bool(request.form.get("biometric_consent"))

    photo_path = None
    if "photo" in request.files:
        photo_file = request.files["photo"]
        if photo_file and photo_file.filename:
            is_valid, err_msg = validate_uploaded_file(photo_file, Config.ALLOWED_IMAGE_EXTENSIONS)
            if not is_valid:
                flash(err_msg, "danger")
                return redirect(url_for("students.index")), 400
            photo_path = save_uploaded_file(photo_file, Config.STUDENTS_FOLDER, prefix=student_id)

    data = {
        "student_id": student_id,
        "full_name": full_name,
        "email": email,
        "gender": gender,
        "classroom_id": classroom_id,
        "biometric_consent": biometric_consent,
        "photo_path": photo_path
    }

    res, msg = student_service.create_student(data)
    if res:
        AuditService.log_event(
            event_type="student_create",
            actor_id=session.get("user_id"),
            actor_username=session.get("username", "staff"),
            actor_role=session.get("user_role", "teacher"),
            target_type="student",
            target_id=res.get("id") if isinstance(res, dict) else None,
            details=f"Added student {full_name} ({student_id})",
            ip_address=request.remote_addr,
        )
        flash(msg, "success")
    else:
        flash(msg, "danger")

    return redirect(url_for("students.index"))

@students_bp.route("/<int:student_id>/delete", methods=["POST"])
@teacher_required
def delete_student(student_id):
    success, msg = student_service.delete_student(student_id)
    if success:
        AuditService.log_event(
            event_type="student_delete",
            actor_id=session.get("user_id"),
            actor_username=session.get("username", "staff"),
            actor_role=session.get("user_role", "teacher"),
            target_type="student",
            target_id=student_id,
            details=f"Deleted/deactivated student record #{student_id}",
            ip_address=request.remote_addr,
        )
        flash(msg, "success")
    else:
        flash(msg, "danger")
    return redirect(url_for("students.index"))

@students_bp.route("/<int:student_id>/edit", methods=["POST"])
@teacher_required
def edit_student(student_id):
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip()
    gender = request.form.get("gender", "Not specified")
    classroom_id = request.form.get("classroom_id", type=int)
    biometric_consent = bool(request.form.get("biometric_consent"))

    data = {
        "full_name": full_name,
        "email": email,
        "gender": gender,
        "classroom_id": classroom_id,
        "biometric_consent": biometric_consent
    }

    if "photo" in request.files:
        photo_file = request.files["photo"]
        if photo_file and photo_file.filename:
            is_valid, err_msg = validate_uploaded_file(photo_file, Config.ALLOWED_IMAGE_EXTENSIONS)
            if not is_valid:
                flash(err_msg, "danger")
                return redirect(url_for("students.index")), 400
            data["photo_path"] = save_uploaded_file(photo_file, Config.STUDENTS_FOLDER, prefix=f"edit_{student_id}")

    res, msg = student_service.update_student(student_id, data)
    if res:
        AuditService.log_event(
            event_type="student_edit",
            actor_id=session.get("user_id"),
            actor_username=session.get("username", "staff"),
            actor_role=session.get("user_role", "teacher"),
            target_type="student",
            target_id=student_id,
            details=f"Updated student #{student_id} ({full_name})",
            ip_address=request.remote_addr,
        )
    if res:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    return redirect(url_for("students.index"))
