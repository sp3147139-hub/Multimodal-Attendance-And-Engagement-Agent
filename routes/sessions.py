import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, session
from routes.auth import login_required, teacher_required
from services.session_service import SessionService
from services.student_service import StudentService
from services.audit_service import AuditService
from utils.file_utils import save_uploaded_file, allowed_file, validate_uploaded_file
from utils.video_utils import create_demo_classroom_video
from utils.audio_utils import create_demo_lecture_audio
from config import Config

sessions_bp = Blueprint("sessions", __name__, url_prefix="/sessions")
session_service = SessionService()
student_service = StudentService()

@sessions_bp.route("/")
@teacher_required
def index():
    teacher_id = session.get("user_id") if session.get("user_role") == "teacher" else None
    all_sessions = session_service.get_all_sessions(teacher_id=teacher_id)
    classrooms = student_service.get_all_classrooms()
    return render_template("teacher/sessions.html", sessions=all_sessions, classrooms=classrooms)

@sessions_bp.route("/new", methods=["POST"])
@teacher_required
def create_session():
    teacher_id = session.get("user_id")
    data = {
        "title": request.form.get("title", "").strip(),
        "course_code": request.form.get("course_code", "").strip(),
        "classroom_id": request.form.get("classroom_id", type=int),
        "video_source": request.form.get("video_source", "webcam"),
        "audio_source": request.form.get("audio_source", "microphone"),
        "notes": request.form.get("notes", "").strip()
    }

    new_sess, msg = session_service.create_session(teacher_id, data)
    if new_sess:
        AuditService.log_event(
            event_type="session_create",
            actor_id=teacher_id,
            actor_username=session.get("username", "teacher"),
            actor_role=session.get("user_role", "teacher"),
            target_type="session",
            target_id=new_sess["id"],
            details=f"Created session '{new_sess['title']}' ({new_sess['course_code']})",
            ip_address=request.remote_addr,
        )
        flash(f"Session '{new_sess['title']}' created successfully!", "success")
        return redirect(url_for("attendance.monitor", session_id=new_sess["id"]))
    else:
        flash(msg, "danger")
        return redirect(url_for("sessions.index"))

@sessions_bp.route("/<int:session_id>")
@teacher_required
def detail(session_id):
    sess_data = session_service.get_session_by_id(session_id)
    if not sess_data:
        flash("Session not found.", "danger")
        return redirect(url_for("sessions.index"))
    return render_template("attendance/monitor.html", session=sess_data)

@sessions_bp.route("/<int:session_id>/upload", methods=["POST"])
@teacher_required
def upload_media(session_id):
    video_path = None
    audio_path = None

    if "video_file" in request.files:
        v_file = request.files["video_file"]
        if v_file and v_file.filename:
            is_valid, err_msg = validate_uploaded_file(v_file, Config.ALLOWED_VIDEO_EXTENSIONS)
            if not is_valid:
                flash(f"Video upload rejected: {err_msg}", "danger")
                return redirect(url_for("sessions.detail", session_id=session_id)), 400
            video_path = save_uploaded_file(v_file, Config.VIDEOS_FOLDER, prefix=f"sess_{session_id}")

    if "audio_file" in request.files:
        a_file = request.files["audio_file"]
        if a_file and a_file.filename:
            is_valid, err_msg = validate_uploaded_file(a_file, Config.ALLOWED_AUDIO_EXTENSIONS)
            if not is_valid:
                flash(f"Audio upload rejected: {err_msg}", "danger")
                return redirect(url_for("sessions.detail", session_id=session_id)), 400
            audio_path = save_uploaded_file(a_file, Config.AUDIO_FOLDER, prefix=f"sess_{session_id}")

    # Run complete multimodal processing pipeline
    success, msg = session_service.process_recorded_media(session_id, video_path=video_path, audio_path=audio_path)
    if success:
        flash("Multimodal analysis and automated attendance processing complete!", "success")
    else:
        flash(f"Processing error: {msg}", "danger")

    return redirect(url_for("analytics.engagement_view", session_id=session_id))

@sessions_bp.route("/<int:session_id>/demo_simulate", methods=["POST"])
@login_required
def demo_simulate(session_id):
    """Generates synthetic classroom video + audio and runs full multimodal analysis."""
    demo_video = Config.VIDEOS_FOLDER / f"demo_sim_{session_id}.mp4"
    demo_audio = Config.AUDIO_FOLDER / f"demo_sim_{session_id}.wav"
    
    create_demo_classroom_video(demo_video, duration_seconds=6)
    create_demo_lecture_audio(demo_audio, duration_seconds=15)

    success, msg = session_service.process_recorded_media(session_id, video_path=str(demo_video), audio_path=str(demo_audio))
    flash("Demo simulation generated and analyzed with full AI pipeline!", "success")
    return redirect(url_for("analytics.engagement_view", session_id=session_id))

@sessions_bp.route("/<int:session_id>/complete", methods=["POST"])
@login_required
def complete(session_id):
    success, msg = session_service.complete_session(session_id)
    if success:
        flash("Session concluded and AI teaching recommendations generated.", "info")
    else:
        flash(msg, "danger")
    return redirect(url_for("analytics.engagement_view", session_id=session_id))
