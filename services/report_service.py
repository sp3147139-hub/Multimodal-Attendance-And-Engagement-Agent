import csv
import io
from pathlib import Path
from datetime import datetime, timezone
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

from database.db import SessionLocal
from database.models import ClassroomSession, AttendanceRecord, Student, EngagementLog, TeachingSuggestion
from config import Config

class ReportService:
    def __init__(self):
        self.reports_dir = Config.REPORTS_FOLDER

    def generate_attendance_csv(self, session_id):
        """Generates CSV string of attendance for a given session."""
        db = SessionLocal()
        try:
            records = db.query(AttendanceRecord).filter_by(session_id=session_id).all()
            session = db.query(ClassroomSession).filter_by(id=session_id).first()

            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["Student ID", "Full Name", "Status", "First Seen", "Last Seen", "Duration (s)", "Confidence", "Method", "Notes"])

            for r in records:
                s_name = r.student.full_name if r.student else "Unknown"
                s_code = r.student.student_id if r.student else "N/A"
                f_seen = r.first_seen_time.strftime("%H:%M:%S") if r.first_seen_time else "-"
                l_seen = r.last_seen_time.strftime("%H:%M:%S") if r.last_seen_time else "-"
                writer.writerow([
                    s_code, s_name, r.status, f_seen, l_seen,
                    round(r.duration_seconds, 1),
                    f"{round(r.detection_confidence * 100, 1)}%",
                    r.verification_method,
                    r.teacher_notes or ""
                ])

            return output.getvalue()
        finally:
            db.close()

    def generate_session_excel(self, session_id):
        """Generates a styled Excel workbook with Attendance and Engagement sheets."""
        db = SessionLocal()
        try:
            session = db.query(ClassroomSession).filter_by(id=session_id).first()
            records = db.query(AttendanceRecord).filter_by(session_id=session_id).all()
            eng_logs = db.query(EngagementLog).filter_by(session_id=session_id).order_by(EngagementLog.timestamp_offset).all()

            wb = openpyxl.Workbook()
            
            # --- Sheet 1: Attendance Roster ---
            ws_att = wb.active
            ws_att.title = "Attendance Roster"

            # Header styles
            header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
            header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
            title_font = Font(name="Segoe UI", size=14, bold=True, color="0284C7")
            border = Border(
                left=Side(style='thin', color='CBD5E1'),
                right=Side(style='thin', color='CBD5E1'),
                top=Side(style='thin', color='CBD5E1'),
                bottom=Side(style='thin', color='CBD5E1')
            )

            ws_att.append([f"Attendance Report: {session.course_code} - {session.title}"])
            ws_att.merge_cells("A1:G1")
            ws_att["A1"].font = title_font
            ws_att.append([f"Generated at: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} | Total Present: {session.total_present}/{session.total_students_enrolled}"])
            ws_att.append([])

            headers = ["Student ID", "Full Name", "Status", "First Seen", "Last Seen", "Confidence", "Method"]
            ws_att.append(headers)

            for col_idx in range(1, len(headers) + 1):
                cell = ws_att.cell(row=4, column=col_idx)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")

            for r in records:
                s_name = r.student.full_name if r.student else "Unknown"
                s_code = r.student.student_id if r.student else "N/A"
                f_seen = r.first_seen_time.strftime("%H:%M:%S") if r.first_seen_time else "-"
                l_seen = r.last_seen_time.strftime("%H:%M:%S") if r.last_seen_time else "-"
                row = [s_code, s_name, r.status, f_seen, l_seen, f"{round(r.detection_confidence * 100, 1)}%", r.verification_method]
                ws_att.append(row)

            # Auto-fit columns
            from openpyxl.utils import get_column_letter
            for col in ws_att.columns:
                max_len = max(len(str(cell.value or '')) for cell in col)
                col_idx = col[0].column
                col_letter = get_column_letter(col_idx)
                ws_att.column_dimensions[col_letter].width = max(max_len + 4, 12)

            # --- Sheet 2: Engagement Timeline ---
            ws_eng = wb.create_sheet(title="Multimodal Analytics")
            ws_eng.append(["Timeline (Sec)", "Visual Score", "Audio Score", "Combined Score", "Category", "Faces Detected"])
            for col_idx in range(1, 7):
                cell = ws_eng.cell(row=1, column=col_idx)
                cell.fill = header_fill
                cell.font = header_font

            for log in eng_logs:
                ws_eng.append([
                    round(log.timestamp_offset, 1),
                    round(log.visual_score, 1),
                    round(log.audio_score, 1),
                    round(log.combined_score, 1),
                    log.category,
                    log.faces_detected_count
                ])

            file_path = self.reports_dir / f"session_{session_id}_report.xlsx"
            wb.save(file_path)
            return file_path
        finally:
            db.close()

    def generate_session_pdf(self, session_id):
        """Generates a high-quality PDF report for attendance, multimodal engagement, and AI suggestions."""
        db = SessionLocal()
        try:
            session = db.query(ClassroomSession).filter_by(id=session_id).first()
            records = db.query(AttendanceRecord).filter_by(session_id=session_id).all()
            suggestion = db.query(TeachingSuggestion).filter_by(session_id=session_id).order_by(TeachingSuggestion.id.desc()).first()

            file_path = self.reports_dir / f"session_{session_id}_report.pdf"
            doc = SimpleDocTemplate(str(file_path), pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
            styles = getSampleStyleSheet()

            # Custom styles
            title_style = ParagraphStyle(
                'DocTitle',
                parent=styles['Heading1'],
                fontSize=20,
                leading=24,
                textColor=colors.HexColor('#0F172A'),
                spaceAfter=6
            )
            subtitle_style = ParagraphStyle(
                'DocSubTitle',
                parent=styles['Normal'],
                fontSize=10,
                textColor=colors.HexColor('#64748B'),
                spaceAfter=15
            )
            h2_style = ParagraphStyle(
                'SectionHeader',
                parent=styles['Heading2'],
                fontSize=13,
                leading=16,
                textColor=colors.HexColor('#0284C7'),
                spaceBefore=12,
                spaceAfter=8
            )
            body_style = ParagraphStyle(
                'BodyDark',
                parent=styles['Normal'],
                fontSize=9.5,
                leading=13,
                textColor=colors.HexColor('#1E293B')
            )

            story = []

            # Header Banner
            story.append(Paragraph("Multimodal Classroom Analytics Report", title_style))
            story.append(Paragraph(
                f"Course: <b>{session.course_code} - {session.title}</b> | Date: {session.start_time.strftime('%Y-%m-%d %H:%M UTC') if session.start_time else 'N/A'}",
                subtitle_style
            ))
            story.append(Spacer(1, 10))

            # Overview KPI Table
            kpi_data = [
                ["Enrolled Students", "Present Students", "Attendance Rate", "Avg Multimodal Engagement", "Status"],
                [
                    str(session.total_students_enrolled),
                    str(session.total_present),
                    f"{round((session.total_present / max(1, session.total_students_enrolled)) * 100, 1)}%",
                    f"{round(session.avg_engagement_score, 1)} / 100",
                    session.status.capitalize()
                ]
            ]
            kpi_table = Table(kpi_data, colWidths=[108, 108, 108, 120, 96])
            kpi_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0F172A')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor('#F8FAFC')),
                ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#CBD5E1')),
            ]))
            story.append(kpi_table)
            story.append(Spacer(1, 15))

            # AI Suggestions Section
            if suggestion:
                story.append(Paragraph("AI Teaching Recommendations & Decision Support", h2_style))
                story.append(Paragraph(f"<b>Executive Feedback:</b> {suggestion.overall_feedback}", body_style))
                story.append(Spacer(1, 6))

                import json
                try:
                    recs = json.loads(suggestion.actionable_recommendations) if suggestion.actionable_recommendations else []
                except:
                    recs = []

                if recs:
                    story.append(Paragraph("<b>Actionable Recommendations:</b>", body_style))
                    for r in recs:
                        story.append(Paragraph(f"• {r}", body_style))
                    story.append(Spacer(1, 6))

                if suggestion.suggested_activities:
                    story.append(Paragraph(f"<b>Suggested Activities:</b> {suggestion.suggested_activities}", body_style))
                if suggestion.pacing_advice:
                    story.append(Paragraph(f"<b>Pacing Guidance:</b> {suggestion.pacing_advice}", body_style))
                story.append(Spacer(1, 15))

            # Attendance Roster Table
            story.append(Paragraph("Student Attendance Roster", h2_style))
            table_data = [["Student ID", "Full Name", "Status", "First Seen", "Confidence", "Method"]]
            for r in records:
                s_name = r.student.full_name if r.student else "Unknown"
                s_code = r.student.student_id if r.student else "N/A"
                f_seen = r.first_seen_time.strftime("%H:%M:%S") if r.first_seen_time else "-"
                table_data.append([
                    s_code, s_name, r.status, f_seen,
                    f"{round(r.detection_confidence * 100, 1)}%",
                    r.verification_method
                ])

            att_table = Table(table_data, colWidths=[90, 150, 75, 75, 75, 75])
            att_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E293B')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8.5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
            ]))
            story.append(att_table)

            doc.build(story)
            return file_path
        finally:
            db.close()
