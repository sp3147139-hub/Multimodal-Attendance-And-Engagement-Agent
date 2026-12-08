from flask import Blueprint, render_template, request, Response, jsonify, flash, redirect, url_for, session
from routes.auth import teacher_required
from services.attendance_service import AttendanceService
from services.session_service import SessionService
from utils.video_utils import generate_live_stream

attendance_bp = Blueprint("attendance", __name__, url_prefix="/attendance")
attendance_service = AttendanceService()
session_service = SessionService()

@attendance_bp.route("/monitor/<int:session_id>")
@teacher_required
def monitor(session_id):
    sess = session_service.get_session_by_id(session_id)
    if not sess:
        flash("Session not found.", "danger")
        return redirect(url_for("sessions.index"))

    records = attendance_service.get_session_attendance(session_id)
    return render_template(
        "attendance/monitor.html",
        session=sess,
        attendance_records=records
    )

@attendance_bp.route("/live/<int:session_id>")
@teacher_required
def live(session_id):
    sess = session_service.get_session_by_id(session_id)
    records = attendance_service.get_session_attendance(session_id)
    return render_template("attendance/live.html", session=sess, attendance_records=records)

@attendance_bp.route("/video_feed/<int:session_id>")
@teacher_required
def video_feed(session_id):
    """Multipart video streaming endpoint displaying live OpenCV detection & tracking overlays."""
    return Response(
        generate_live_stream(session_id),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )

@attendance_bp.route("/api/<int:session_id>/records")
@teacher_required
def api_records(session_id):
    records = attendance_service.get_session_attendance(session_id)
    return jsonify(records)

@attendance_bp.route("/api/override", methods=["POST"])
@teacher_required
def manual_override():
    data = request.get_json() or {}
    record_id = data.get("record_id")
    new_status = data.get("status")
    notes = data.get("notes")

    if not record_id or not new_status:
        return jsonify({"success": False, "message": "Missing required fields"}), 400

    success, msg = attendance_service.update_attendance_status(
        record_id,
        new_status,
        notes,
        actor_id=session.get("user_id"),
        actor_username=session.get("username", "teacher"),
        actor_role=session.get("user_role", "teacher"),
        ip_address=request.remote_addr,
    )
    return jsonify({"success": success, "message": msg})
