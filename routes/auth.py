import time
from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, g
from database.db import SessionLocal
from database.models import User, Student, Classroom
from services.audit_service import AuditService
from utils.file_utils import save_uploaded_file, allowed_file, validate_uploaded_file
from config import Config

auth_bp = Blueprint("auth", __name__)

def get_current_user():
    if "user_id" not in session:
        return None
    db = SessionLocal()
    try:
        if session.get("user_role") == "student":
            return db.query(Student).filter_by(id=session["user_id"]).first()
        user = db.query(User).filter_by(id=session["user_id"]).first()
        return user
    finally:
        db.close()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("auth.login", next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("auth.login"))
        if session.get("user_role") != "admin":
            flash("Access denied. Administrator privileges required.", "danger")
            if session.get("user_role") == "student":
                return redirect(url_for("students.student_portal"))
            return redirect(url_for("teacher.dashboard"))
        return f(*args, **kwargs)
    return decorated_function

def teacher_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("auth.login"))
        if session.get("user_role") == "student":
            flash("Access denied. Teacher or administrator privileges required.", "danger")
            return redirect(url_for("students.student_portal"))
        return f(*args, **kwargs)
    return decorated_function

def student_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("auth.login"))
        if session.get("user_role") != "student":
            flash("Access denied. Student account required.", "danger")
            return redirect(url_for("teacher.dashboard"))
        return f(*args, **kwargs)
    return decorated_function

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Student registration endpoint."""
    if "user_id" in session:
        if session.get("user_role") == "student":
            return redirect(url_for("students.student_portal"))
        elif session.get("user_role") == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("teacher.dashboard"))

    db = SessionLocal()
    try:
        classrooms = db.query(Classroom).all()

        if request.method == "POST":
            student_id = request.form.get("student_id", "").strip().upper()
            full_name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "").strip()
            confirm_password = request.form.get("confirm_password", "").strip()
            gender = request.form.get("gender", "Not specified")
            classroom_id = request.form.get("classroom_id", type=int)
            biometric_consent = bool(request.form.get("biometric_consent"))

            if not student_id or not full_name or not email or not password:
                flash("Please fill in all required fields.", "danger")
                return render_template("register.html", classrooms=classrooms)

            if password != confirm_password:
                flash("Passwords do not match.", "danger")
                return render_template("register.html", classrooms=classrooms)

            if len(password) < 6:
                flash("Password must be at least 6 characters.", "danger")
                return render_template("register.html", classrooms=classrooms)

            # Check existing student ID or Email
            existing = db.query(Student).filter(
                (Student.student_id == student_id) | (Student.email == email)
            ).first()
            if existing:
                flash(f"A student with Student ID '{student_id}' or Email '{email}' already exists.", "danger")
                return render_template("register.html", classrooms=classrooms)

            photo_path = None
            if "photo" in request.files:
                photo_file = request.files["photo"]
                if photo_file and photo_file.filename:
                    is_valid, err_msg = validate_uploaded_file(photo_file, Config.ALLOWED_IMAGE_EXTENSIONS)
                    if not is_valid:
                        flash(err_msg, "danger")
                        return render_template("register.html", classrooms=classrooms), 400
                    photo_path = save_uploaded_file(photo_file, Config.STUDENTS_FOLDER, prefix=student_id)

            new_student = Student(
                student_id=student_id,
                full_name=full_name,
                email=email,
                gender=gender,
                classroom_id=classroom_id,
                biometric_consent=biometric_consent,
                photo_path=photo_path,
                is_active=True
            )
            new_student.set_password(password)
            db.add(new_student)
            db.commit()

            AuditService.log_event(
                event_type="student_register",
                actor_id=new_student.id,
                actor_username=student_id,
                actor_role="student",
                target_type="student",
                target_id=new_student.id,
                details=f"New student registered: {full_name} ({student_id})",
                ip_address=request.remote_addr,
            )

            flash("Registration successful! You can now log in with your Student ID or Email.", "success")
            return redirect(url_for("auth.login", registered_id=student_id))

        return render_template("register.html", classrooms=classrooms)
    finally:
        db.close()

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        if session.get("user_role") == "admin":
            return redirect(url_for("admin.dashboard"))
        elif session.get("user_role") == "student":
            return redirect(url_for("students.student_portal"))
        return redirect(url_for("teacher.dashboard"))

    if request.method == "POST":
        username_or_email = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        db = SessionLocal()
        try:
            # First check staff (Admin / Teacher)
            user = db.query(User).filter(
                (User.username == username_or_email) | (User.email == username_or_email)
            ).first()

            if user and user.check_password(password):
                if not user.is_active:
                    flash("This account has been deactivated. Please contact an administrator.", "danger")
                    return render_template("login.html")

                session.permanent = True
                session["user_id"] = user.id
                session["username"] = user.username
                session["user_role"] = user.role
                session["user_name"] = user.full_name
                session["last_activity"] = time.time()

                AuditService.log_event(
                    event_type="login_success",
                    actor_id=user.id,
                    actor_username=user.username,
                    actor_role=user.role,
                    details=f"User {user.username} logged in",
                    ip_address=request.remote_addr,
                )
                flash(f"Welcome back, {user.full_name}!", "success")

                next_page = request.args.get("next")
                if next_page and not next_page.startswith("//"):
                    return redirect(next_page)

                if user.role == "admin":
                    return redirect(url_for("admin.dashboard"))
                return redirect(url_for("teacher.dashboard"))

            # Next check Student table (by student_id or email)
            student = db.query(Student).filter(
                (Student.student_id == username_or_email.upper()) | 
                (Student.student_id == username_or_email) | 
                (Student.email == username_or_email.lower())
            ).first()

            if student:
                # If student doesn't have password set yet, allow default Student@123
                valid_pass = False
                if student.password_hash:
                    valid_pass = student.check_password(password)
                elif password in ["Student@123", student.student_id]:
                    student.set_password(password)
                    db.commit()
                    valid_pass = True

                if valid_pass:
                    if not student.is_active:
                        flash("Your student account is inactive. Please contact administration.", "danger")
                        return render_template("login.html")

                    session.permanent = True
                    session["user_id"] = student.id
                    session["username"] = student.student_id
                    session["user_role"] = "student"
                    session["user_name"] = student.full_name
                    session["last_activity"] = time.time()

                    AuditService.log_event(
                        event_type="login_success",
                        actor_id=student.id,
                        actor_username=student.student_id,
                        actor_role="student",
                        details=f"Student {student.student_id} logged in to Student Portal",
                        ip_address=request.remote_addr,
                    )
                    flash(f"Welcome, {student.full_name}! Successfully signed in to Student Portal.", "success")
                    return redirect(url_for("students.student_portal"))

            AuditService.log_event(
                event_type="login_failed",
                actor_username=username_or_email or "unknown",
                actor_role="anonymous",
                details=f"Failed login attempt for identifier '{username_or_email}'",
                ip_address=request.remote_addr,
            )
            flash("Invalid credentials. Please verify your username/email and password.", "danger")
        finally:
            db.close()

    return render_template("login.html")

@auth_bp.route("/logout")
def logout():
    if "user_id" in session:
        AuditService.log_event(
            event_type="logout",
            actor_id=session.get("user_id"),
            actor_username=session.get("username", "unknown"),
            actor_role=session.get("user_role", "unknown"),
            details="User logged out",
            ip_address=request.remote_addr,
        )
    session.clear()
    flash("You have been logged out safely.", "info")
    return redirect(url_for("auth.login"))
