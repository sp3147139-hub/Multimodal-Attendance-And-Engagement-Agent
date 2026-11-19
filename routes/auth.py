from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, g
from database.db import SessionLocal
from database.models import User

auth_bp = Blueprint("auth", __name__)

def get_current_user():
    if "user_id" not in session:
        return None
    db = SessionLocal()
    try:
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
            return redirect(url_for("teacher.dashboard"))
        return f(*args, **kwargs)
    return decorated_function

def teacher_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated_function

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        if session.get("user_role") == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("teacher.dashboard"))

    if request.method == "POST":
        username_or_email = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        db = SessionLocal()
        try:
            user = db.query(User).filter(
                (User.username == username_or_email) | (User.email == username_or_email)
            ).first()

            if user and user.check_password(password):
                if not user.is_active:
                    flash("This account has been deactivated. Please contact an administrator.", "danger")
                    return render_template("login.html")

                session["user_id"] = user.id
                session["username"] = user.username
                session["user_role"] = user.role
                session["user_name"] = user.full_name
                flash(f"Welcome back, {user.full_name}!", "success")

                next_page = request.args.get("next")
                if next_page and not next_page.startswith("//"):
                    return redirect(next_page)

                if user.role == "admin":
                    return redirect(url_for("admin.dashboard"))
                return redirect(url_for("teacher.dashboard"))
            else:
                flash("Invalid username/email or password.", "danger")
        finally:
            db.close()

    return render_template("login.html")

@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out safely.", "info")
    return redirect(url_for("auth.login"))
