import json
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from routes.auth import login_required
from database.db import SessionLocal
from database.models import ClassroomSession, TeachingSuggestion, EngagementLog, AudioLog
from ai_engine.teaching_suggestions import TeachingSuggestionEngine
from services.session_service import SessionService

ai_bp = Blueprint("ai", __name__, url_prefix="/ai")
suggestion_engine = TeachingSuggestionEngine()
session_service = SessionService()

@ai_bp.route("/suggestions/<int:session_id>")
@login_required
def suggestions_view(session_id):
    sess = session_service.get_session_by_id(session_id)
    if not sess:
        flash("Session not found.", "danger")
        return redirect(url_for("sessions.index"))

    db = SessionLocal()
    try:
        suggestion = db.query(TeachingSuggestion).filter_by(session_id=session_id).order_by(TeachingSuggestion.id.desc()).first()
        sug_dict = suggestion.to_dict() if suggestion else None
        
        is_gemini_active = suggestion_engine.gemini.is_available()

        return render_template(
            "teacher/suggestions.html",
            session=sess,
            suggestion=sug_dict,
            is_gemini_active=is_gemini_active,
            gemini_model=suggestion_engine.gemini.model
        )
    finally:
        db.close()

@ai_bp.route("/generate/<int:session_id>", methods=["POST"])
@login_required
def generate_suggestions(session_id):
    db = SessionLocal()
    try:
        session_obj = db.query(ClassroomSession).filter_by(id=session_id).first()
        if not session_obj:
            flash("Session not found.", "danger")
            return redirect(url_for("sessions.index"))

        engagement_logs = db.query(EngagementLog).filter_by(session_id=session_id).order_by(EngagementLog.timestamp_offset).all()
        audio_logs = db.query(AudioLog).filter_by(session_id=session_id).order_by(AudioLog.timestamp_offset).all()

        results = suggestion_engine.generate_suggestions_for_session(session_obj, engagement_logs, audio_logs)

        # Store in database
        sug = TeachingSuggestion(
            session_id=session_id,
            generated_by=results.get("generated_by", "local-rule-engine"),
            low_engagement_intervals=json.dumps(results.get("low_engagement_intervals", [])),
            overall_feedback=results.get("overall_feedback", "Suggestions generated."),
            actionable_recommendations=json.dumps(results.get("actionable_recommendations", [])),
            suggested_activities=results.get("suggested_activities", ""),
            pacing_advice=results.get("pacing_advice", "")
        )
        db.add(sug)
        db.commit()

        flash(f"Teaching suggestions generated successfully via {results.get('generated_by', 'AI Engine')}!", "success")
        return redirect(url_for("ai.suggestions_view", session_id=session_id))
    finally:
        db.close()
