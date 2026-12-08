from flask import Blueprint, render_template, jsonify, flash, redirect, url_for
from routes.auth import login_required, teacher_required
from database.db import SessionLocal
from database.models import ClassroomSession, EngagementLog, AudioLog, AttendanceRecord
from services.session_service import SessionService
from ai_engine.model_evaluation import run_full_model_evaluation

analytics_bp = Blueprint("analytics", __name__, url_prefix="/analytics")
session_service = SessionService()

@analytics_bp.route("/engagement/<int:session_id>")
@login_required
def engagement_view(session_id):
    sess = session_service.get_session_by_id(session_id)
    if not sess:
        flash("Session not found.", "danger")
        return redirect(url_for("sessions.index"))

    db = SessionLocal()
    try:
        eng_logs = db.query(EngagementLog).filter_by(session_id=session_id).order_by(EngagementLog.timestamp_offset).all()
        audio_logs = db.query(AudioLog).filter_by(session_id=session_id).order_by(AudioLog.timestamp_offset).all()
        att_records = db.query(AttendanceRecord).filter_by(session_id=session_id).all()

        eng_list = [e.to_dict() for e in eng_logs]
        aud_list = [a.to_dict() for a in audio_logs]
        att_list = [r.to_dict() for r in att_records]

        # Calculate high/moderate/low distribution
        cats = [e.category for e in eng_logs]
        cat_dist = {
            "high": cats.count("High Engagement"),
            "moderate": cats.count("Moderate Engagement"),
            "low": cats.count("Low Observable Engagement")
        }

        return render_template(
            "analytics/engagement.html",
            session=sess,
            engagement_logs=eng_list,
            audio_logs=aud_list,
            attendance_records=att_list,
            category_distribution=cat_dist
        )
    finally:
        db.close()

@analytics_bp.route("/audio/<int:session_id>")
@login_required
def audio_view(session_id):
    sess = session_service.get_session_by_id(session_id)
    if not sess:
        flash("Session not found.", "danger")
        return redirect(url_for("sessions.index"))

    db = SessionLocal()
    try:
        audio_logs = db.query(AudioLog).filter_by(session_id=session_id).order_by(AudioLog.timestamp_offset).all()
        aud_list = [a.to_dict() for a in audio_logs]
        return render_template("analytics/audio.html", session=sess, audio_logs=aud_list)
    finally:
        db.close()

@analytics_bp.route("/api/<int:session_id>/timeseries")
@login_required
def api_timeseries(session_id):
    """Provides structured time-series data for Chart.js rendering."""
    db = SessionLocal()
    try:
        eng_logs = db.query(EngagementLog).filter_by(session_id=session_id).order_by(EngagementLog.timestamp_offset).all()
        audio_logs = db.query(AudioLog).filter_by(session_id=session_id).order_by(AudioLog.timestamp_offset).all()

        timestamps = [f"{int(e.timestamp_offset/60):02d}:{int(e.timestamp_offset%60):02d}" for e in eng_logs]
        visual_scores = [e.visual_score for e in eng_logs]
        audio_scores = [e.audio_score for e in eng_logs]
        combined_scores = [e.combined_score for e in eng_logs]
        inactivity_ratios = [round(e.inactivity_ratio * 100, 1) for e in eng_logs]

        rms_energies = [a.rms_energy for a in audio_logs]
        zcrs = [a.zero_crossing_rate for a in audio_logs]
        interactions = [a.interaction_level for a in audio_logs]

        return jsonify({
            "timestamps": timestamps,
            "visual_scores": visual_scores,
            "audio_scores": audio_scores,
            "combined_scores": combined_scores,
            "inactivity_ratios": inactivity_ratios,
            "rms_energies": rms_energies,
            "zcrs": zcrs,
            "interactions": interactions
        })
    finally:
        db.close()

@analytics_bp.route("/evaluation")
@teacher_required
def model_evaluation():
    report = run_full_model_evaluation()
    return render_template("analytics/evaluation.html", report=report)

@analytics_bp.route("/api/evaluation")
@teacher_required
def api_model_evaluation():
    report = run_full_model_evaluation()
    return jsonify(report)
