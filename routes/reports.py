from flask import Blueprint, render_template, send_file, flash, redirect, url_for, Response, request
from routes.auth import login_required
from services.report_service import ReportService
from services.session_service import SessionService
from database.db import SessionLocal
from database.models import ClassroomSession

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")
report_service = ReportService()
session_service = SessionService()

@reports_bp.route("/")
@login_required
def index():
    sessions = session_service.get_all_sessions()
    return render_template("reports/index.html", sessions=sessions)

@reports_bp.route("/csv/<int:session_id>")
@login_required
def export_csv(session_id):
    csv_data = report_service.generate_attendance_csv(session_id)
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment;filename=attendance_session_{session_id}.csv"}
    )

@reports_bp.route("/excel/<int:session_id>")
@login_required
def export_excel(session_id):
    file_path = report_service.generate_session_excel(session_id)
    return send_file(
        file_path,
        as_attachment=True,
        download_name=f"session_{session_id}_multimodal_report.xlsx"
    )

@reports_bp.route("/pdf/<int:session_id>")
@login_required
def export_pdf(session_id):
    file_path = report_service.generate_session_pdf(session_id)
    return send_file(
        file_path,
        as_attachment=True,
        download_name=f"session_{session_id}_analytics_report.pdf"
    )
