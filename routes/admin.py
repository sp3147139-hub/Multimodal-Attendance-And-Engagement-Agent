from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, session
from routes.auth import admin_required
from database.db import SessionLocal
from database.models import User, Student, Classroom, ClassroomSession, AttendanceRecord
from services.audit_service import AuditService

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    db = SessionLocal()
    try:
        total_students = db.query(Student).filter_by(is_active=True).count()
        total_teachers = db.query(User).filter_by(role="teacher", is_active=True).count()
        total_classrooms = db.query(Classroom).count()
        total_sessions = db.query(ClassroomSession).count()
        
        # Recent sessions
        recent_sessions = db.query(ClassroomSession).order_by(ClassroomSession.start_time.desc()).limit(5).all()
        recent_sessions_data = [s.to_dict() for s in recent_sessions]
        
        # Calculate overall attendance average
        all_completed = db.query(ClassroomSession).filter_by(status="completed").all()
        avg_att = 0.0
        avg_eng = 0.0
        if all_completed:
            total_present = sum(s.total_present for s in all_completed)
            total_enrolled = sum(s.total_students_enrolled for s in all_completed)
            avg_att = round((total_present / max(1, total_enrolled)) * 100, 1)
            avg_eng = round(sum(s.avg_engagement_score for s in all_completed) / len(all_completed), 1)

        return render_template(
            "admin/dashboard.html",
            total_students=total_students,
            total_teachers=total_teachers,
            total_classrooms=total_classrooms,
            total_sessions=total_sessions,
            avg_attendance=avg_att,
            avg_engagement=avg_eng,
            recent_sessions=recent_sessions_data
        )
    finally:
        db.close()

@admin_bp.route("/teachers", methods=["GET", "POST"])
@admin_required
def manage_teachers():
    db = SessionLocal()
    try:
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            email = request.form.get("email", "").strip()
            full_name = request.form.get("full_name", "").strip()
            department = request.form.get("department", "Computer Science")
            password = request.form.get("password", "").strip()

            existing = db.query(User).filter((User.username == username) | (User.email == email)).first()
            if existing:
                flash("Username or email already exists.", "danger")
            else:
                new_teacher = User(
                    username=username,
                    email=email,
                    full_name=full_name,
                    department=department,
                    role="teacher"
                )
                new_teacher.set_password(password if password else "Teacher@123")
                db.add(new_teacher)
                db.commit()
                AuditService.log_event(
                    event_type="admin_create_teacher",
                    actor_id=session.get("user_id"),
                    actor_username=session.get("username", "admin"),
                    actor_role=session.get("user_role", "admin"),
                    target_type="user",
                    target_id=new_teacher.id,
                    details=f"Registered teacher {full_name} ({username})",
                    ip_address=request.remote_addr,
                )
                flash(f"Teacher {full_name} registered successfully.", "success")
            return redirect(url_for("admin.manage_teachers"))

        teachers = db.query(User).filter_by(role="teacher").order_by(User.id.desc()).all()
        return render_template("admin/teachers.html", teachers=[t.to_dict() for t in teachers])
    finally:
        db.close()

@admin_bp.route("/classrooms", methods=["GET", "POST"])
@admin_required
def manage_classrooms():
    db = SessionLocal()
    try:
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            code = request.form.get("code", "").strip()
            capacity = int(request.form.get("capacity", 40))
            description = request.form.get("description", "").strip()

            existing = db.query(Classroom).filter_by(code=code).first()
            if existing:
                flash(f"Classroom with code '{code}' already exists.", "danger")
            else:
                cr = Classroom(name=name, code=code, capacity=capacity, description=description)
                db.add(cr)
                db.commit()
                AuditService.log_event(
                    event_type="admin_create_classroom",
                    actor_id=session.get("user_id"),
                    actor_username=session.get("username", "admin"),
                    actor_role=session.get("user_role", "admin"),
                    target_type="classroom",
                    target_id=cr.id,
                    details=f"Added classroom '{name}' ({code})",
                    ip_address=request.remote_addr,
                )
                flash(f"Classroom '{name}' added successfully.", "success")
            return redirect(url_for("admin.manage_classrooms"))

        classrooms = db.query(Classroom).all()
        return render_template("admin/classrooms.html", classrooms=[c.to_dict() for c in classrooms])
    finally:
        db.close()

@admin_bp.route("/audit-logs")
@admin_required
def audit_logs():
    event_filter = request.args.get("event_type", "").strip() or None
    role_filter = request.args.get("actor_role", "").strip() or None
    logs = AuditService.get_logs(event_type=event_filter, actor_role=role_filter, limit=200)
    return render_template(
        "admin/audit_logs.html",
        logs=logs,
        selected_event=event_filter or "",
        selected_role=role_filter or "",
    )

@admin_bp.route("/api/audit-logs")
@admin_required
def api_audit_logs():
    event_filter = request.args.get("event_type", "").strip() or None
    role_filter = request.args.get("actor_role", "").strip() or None
    logs = AuditService.get_logs(event_type=event_filter, actor_role=role_filter, limit=200)
    return jsonify({"logs": logs, "count": len(logs)})
