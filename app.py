import os
import time
from flask import Flask, redirect, url_for, session, render_template, request, jsonify, flash
from config import Config
from database.db import init_db, SessionLocal
from database.models import User
from services.audit_service import AuditService

# Import Blueprints
from routes.auth import auth_bp
from routes.admin import admin_bp
from routes.teacher import teacher_bp
from routes.students import students_bp
from routes.attendance import attendance_bp
from routes.sessions import sessions_bp
from routes.analytics import analytics_bp
from routes.reports import reports_bp
from routes.ai import ai_bp

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize Database Tables
    with app.app_context():
        init_db()

    # Register Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(teacher_bp)
    app.register_blueprint(students_bp)
    app.register_blueprint(attendance_bp)
    app.register_blueprint(sessions_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(ai_bp)

    @app.before_request
    def enforce_session_expiry():
        if "user_id" in session:
            now = time.time()
            last_activity = session.get("last_activity")
            lifetime = app.config.get("PERMANENT_SESSION_LIFETIME")
            max_idle = lifetime.total_seconds() if lifetime else 1800

            if last_activity is not None and (now - float(last_activity)) > max_idle:
                actor_id = session.get("user_id")
                actor_username = session.get("username", "unknown")
                actor_role = session.get("user_role", "unknown")
                session.clear()
                AuditService.log_event(
                    event_type="session_expired",
                    actor_id=actor_id,
                    actor_username=actor_username,
                    actor_role=actor_role,
                    details="Session expired due to inactivity",
                    ip_address=request.remote_addr,
                )
                if "/api/" in request.path:
                    return jsonify({"success": False, "message": "Session expired. Please log in again."}), 401
                flash("Your session has expired due to inactivity. Please log in again.", "warning")
                return redirect(url_for("auth.login"))

            session["last_activity"] = now

    @app.context_processor
    def inject_user():
        current_user = None
        if "user_id" in session:
            db = SessionLocal()
            try:
                if session.get("user_role") == "student":
                    from database.models import Student
                    current_user = db.query(Student).filter_by(id=session["user_id"]).first()
                else:
                    current_user = db.query(User).filter_by(id=session["user_id"]).first()
            finally:
                db.close()
        return dict(current_user=current_user)

    @app.route("/")
    def index():
        if "user_id" in session:
            if session.get("user_role") == "admin":
                return redirect(url_for("admin.dashboard"))
            elif session.get("user_role") == "student":
                return redirect(url_for("students.student_portal"))
            return redirect(url_for("teacher.dashboard"))
        return redirect(url_for("auth.login"))

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template("login.html", error="Page not found (404)"), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        return render_template("login.html", error="Internal Server Error (500)"), 500

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=True)
