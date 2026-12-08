"""
Multimodal Attendance & Engagement Agent - Streamlit Dashboard
EPIC 6 (Activity 6.2): Launch Optional Streamlit Dashboard
"""

import os
import sys
import math
import numpy as np
import pandas as pd
import streamlit as st
import cv2
from PIL import Image

# Ensure root directory is in sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from database.db import SessionLocal, init_db
from database.seed import seed_database
from database.models import (
    ClassroomSession,
    AttendanceRecord,
    Student,
    Classroom,
    EngagementLog,
    AudioLog,
    TeachingSuggestion,
    User,
    AuditLog
)
from services.audit_service import AuditService
from ai_engine.face_detection import FaceDetector
from ai_engine.head_pose import HeadPoseEstimator
from ai_engine.teaching_suggestions import TeachingSuggestionEngine
from ai_engine.model_evaluation import run_full_model_evaluation

# ---------------------------------------------------------
# Page Configuration & Styling
# ---------------------------------------------------------
st.set_page_config(
    page_title="Multimodal Attendance & Engagement Dashboard",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Dark Theme Styling matching Flask SaaS Application
st.markdown("""
<style>
    /* Global Styles */
    .stApp {
        background: linear-gradient(135deg, #070a12 0%, #0d1322 100%);
        color: #f1f5f9;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    
    /* Headers & Text */
    h1, h2, h3, h4, h5, h6 {
        color: #ffffff !important;
        font-weight: 700 !important;
    }
    
    /* Metrics */
    div[data-testid="stMetricValue"] {
        color: #38bdf8 !important;
        font-weight: 700 !important;
    }
    div[data-testid="stMetricLabel"] {
        color: #94a3b8 !important;
        font-weight: 500 !important;
    }
    div[data-testid="stMetric"] {
        background: rgba(15, 23, 42, 0.65);
        border: 1px solid rgba(56, 189, 248, 0.2);
        padding: 1rem 1.25rem;
        border-radius: 12px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25);
    }
    
    /* Card Container */
    .glass-card {
        background: rgba(15, 23, 42, 0.65);
        border: 1px solid rgba(148, 163, 184, 0.15);
        border-radius: 14px;
        padding: 1.5rem;
        margin-bottom: 1.5rem;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
    }
    
    /* Badges */
    .badge-present {
        background: rgba(16, 185, 129, 0.2);
        color: #34d399;
        padding: 0.25rem 0.6rem;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.85rem;
        border: 1px solid rgba(16, 185, 129, 0.35);
    }
    .badge-absent {
        background: rgba(239, 68, 68, 0.2);
        color: #f87171;
        padding: 0.25rem 0.6rem;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.85rem;
        border: 1px solid rgba(239, 68, 68, 0.35);
    }
    .badge-late {
        background: rgba(245, 158, 11, 0.2);
        color: #fbbf24;
        padding: 0.25rem 0.6rem;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.85rem;
        border: 1px solid rgba(245, 158, 11, 0.35);
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# Database Helper
# ---------------------------------------------------------
def get_db_session():
    init_db()
    seed_database()
    return SessionLocal()

# ---------------------------------------------------------
# Sidebar Navigation
# ---------------------------------------------------------
st.sidebar.image("https://img.icons8.com/fluency/96/artificial-intelligence.png", width=64)
st.sidebar.title("🛡️ Aegis Multimodal")
st.sidebar.caption("Intelligent Decision-Support & Multimodal Analytics")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navigation Menu",
    [
        "📊 Executive Overview",
        "📋 Session Attendance Ledger",
        "🧠 Multimodal Engagement & Fusion",
        "🎙️ Acoustic Analysis & Dynamics",
        "🤖 AI Pedagogical Insights",
        "📈 Model Evaluation",
        "🛡️ Security Audit Logs",
        "📷 Vision & Attention Tester"
    ]
)

st.sidebar.markdown("---")
st.sidebar.info("""
**SmartBridge Capstone Project**  
**Activity 6.2:** Optional Streamlit Dashboard  
- Face Tracking & Sustained Presence  
- Multimodal Visual & Acoustic Fusion  
- 3-Warning Auto Absence Enforcement  
""")

# ---------------------------------------------------------
# 1. Executive Overview Page
# ---------------------------------------------------------
if page == "📊 Executive Overview":
    st.title("📊 Executive Classroom Analytics Overview")
    st.write("Real-time aggregated indicators across institutional classrooms and lectures.")

    db = get_db_session()
    try:
        total_classrooms = db.query(Classroom).count()
        total_students = db.query(Student).count()
        total_sessions = db.query(ClassroomSession).count()
        records = db.query(AttendanceRecord).all()
        
        present_count = sum(1 for r in records if r.status in ["Present", "Late"])
        total_records = max(1, len(records))
        overall_attendance_rate = round((present_count / total_records) * 100, 1)

        sessions = db.query(ClassroomSession).order_by(ClassroomSession.id.desc()).all()
        avg_engagement = round(
            float(np.mean([s.avg_engagement_score for s in sessions])) if sessions else 0.0,
            1
        )
        total_warnings = sum(r.warning_count or 0 for r in records)

        # KPI Metrics Row
        col1, col2, col3, col4, col5 = st.columns(5)
        col1.metric("Enrolled Students", total_students, "Active")
        col2.metric("Total Sessions", total_sessions, "Lectures")
        col3.metric("Attendance Rate", f"{overall_attendance_rate}%", "Overall")
        col4.metric("Avg Engagement", f"{avg_engagement}%", "Fusion")
        col5.metric("Total Warnings", total_warnings, "Look-away/Phone")

        st.markdown("<br>", unsafe_allow_html=True)

        # Recent Sessions Table
        st.subheader("Recent Classroom Sessions")
        if sessions:
            sess_data = []
            for s in sessions:
                sess_data.append({
                    "ID": s.id,
                    "Title": s.title,
                    "Course": s.course_code,
                    "Classroom": s.classroom.name if s.classroom else "N/A",
                    "Teacher": s.teacher.full_name if s.teacher else "N/A",
                    "Status": s.status.upper(),
                    "Present / Total": f"{s.total_present} / {s.total_students_enrolled}",
                    "Attendance Rate (%)": f"{round((s.total_present / max(1, s.total_students_enrolled)) * 100, 1)}%",
                    "Avg Engagement (%)": f"{round(s.avg_engagement_score, 1)}%"
                })
            df_sess = pd.DataFrame(sess_data)
            st.dataframe(df_sess, use_container_width=True, hide_index=True)
        else:
            st.info("No classroom sessions found in the database.")

        st.markdown("<br>", unsafe_allow_html=True)
        col_chart1, col_chart2 = st.columns(2)

        with col_chart1:
            st.subheader("Attendance Status Breakdown")
            if records:
                status_counts = pd.Series([r.status for r in records]).value_counts()
                st.bar_chart(status_counts)
            else:
                st.write("No attendance logs available.")

        with col_chart2:
            st.subheader("Session Engagement Progression")
            if sessions:
                eng_df = pd.DataFrame({
                    "Session": [s.title[:15] + "..." for s in sessions[::-1]],
                    "Engagement (%)": [s.avg_engagement_score for s in sessions[::-1]]
                }).set_index("Session")
                st.line_chart(eng_df)
            else:
                st.write("No session records available.")

    finally:
        db.close()

# ---------------------------------------------------------
# 2. Session Attendance Ledger Page
# ---------------------------------------------------------
elif page == "📋 Session Attendance Ledger":
    st.title("📋 Session Attendance Ledger")
    st.write("Inspect student attendance verified by sustained face presence and attention tracking.")

    db = get_db_session()
    try:
        sessions = db.query(ClassroomSession).order_by(ClassroomSession.id.desc()).all()
        if not sessions:
            st.warning("No sessions available to inspect.")
        else:
            session_options = {
                f"Session #{s.id}: {s.title} ({s.course_code})": s.id
                for s in sessions
            }
            selected_label = st.selectbox("Select Classroom Session:", list(session_options.keys()))
            selected_sess_id = session_options[selected_label]
            selected_session = db.query(ClassroomSession).filter_by(id=selected_sess_id).first()

            records = db.query(AttendanceRecord).filter_by(session_id=selected_sess_id).all()

            col_m1, col_m2, col_m3, col_m4 = st.columns(4)
            present_c = sum(1 for r in records if r.status == "Present")
            late_c = sum(1 for r in records if r.status == "Late")
            absent_c = sum(1 for r in records if r.status == "Absent")
            warnings_c = sum(r.warning_count or 0 for r in records)

            col_m1.metric("Present", present_c, f"{round((present_c/max(1, len(records)))*100, 1)}%")
            col_m2.metric("Late", late_c)
            col_m3.metric("Absent", absent_c)
            col_m4.metric("Warnings Issued", warnings_c, "Look-away / Inattentive")

            st.markdown("---")

            # Filter controls
            col_f1, col_f2 = st.columns([2, 1])
            with col_f1:
                search_query = st.text_input("🔍 Search Student Name or ID", "").strip().lower()
            with col_f2:
                status_filter = st.selectbox("Status Filter", ["All", "Present", "Late", "Absent"])

            rows = []
            for r in records:
                stu = r.student
                stu_id = stu.student_id if stu else "N/A"
                stu_name = stu.full_name if stu else "Unknown"

                # Apply filters
                if status_filter != "All" and r.status != status_filter:
                    continue
                if search_query and (search_query not in stu_name.lower() and search_query not in stu_id.lower()):
                    continue

                conf = r.detection_confidence or 0.0
                conf_pct = round(conf * 100, 1) if conf <= 1.0 else round(conf, 1)

                rows.append({
                    "Student ID": stu_id,
                    "Full Name": stu_name,
                    "Status": r.status,
                    "Duration": f"{round(r.duration_seconds / 60, 1)} mins",
                    "Detection Confidence": f"{conf_pct}%",
                    "Warnings": f"⚠️ {r.warning_count}/3" if (r.warning_count or 0) > 0 else "0",
                    "Verification Method": r.verification_method or "face_sustained",
                    "Teacher Notes": r.teacher_notes or "Regular attendance"
                })

            df_display = pd.DataFrame(rows)
            if not df_display.empty:
                st.dataframe(df_display, use_container_width=True, hide_index=True)

                # Export CSV button
                csv_bytes = df_display.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="📥 Download Session Attendance CSV",
                    data=csv_bytes,
                    file_name=f"session_{selected_sess_id}_attendance.csv",
                    mime="text/csv"
                )
            else:
                st.info("No student records match the selected filter.")
    finally:
        db.close()

# ---------------------------------------------------------
# 3. Multimodal Engagement & Fusion Page
# ---------------------------------------------------------
elif page == "🧠 Multimodal Engagement & Fusion":
    st.title("🧠 Multimodal Engagement & Attention Fusion")
    st.write("Visual behavioral indicators (60%) fused with acoustic interaction signals (40%).")

    db = get_db_session()
    try:
        sessions = db.query(ClassroomSession).order_by(ClassroomSession.id.desc()).all()
        if not sessions:
            st.warning("No sessions available.")
        else:
            session_options = {
                f"Session #{s.id}: {s.title}": s.id
                for s in sessions
            }
            selected_label = st.selectbox("Select Session:", list(session_options.keys()))
            selected_sess_id = session_options[selected_label]

            # Fetch engagement logs
            logs = db.query(EngagementLog).filter_by(session_id=selected_sess_id).order_by(EngagementLog.timestamp_seconds.asc()).all()

            if logs:
                timeline_data = {
                    "Time (mins)": [round(l.timestamp_seconds / 60, 1) for l in logs],
                    "Fusion Score (%)": [round(l.engagement_score * 100, 1) if l.engagement_score <= 1.0 else round(l.engagement_score, 1) for l in logs],
                    "Visual Attention (%)": [round(l.visual_attention_score * 100, 1) if l.visual_attention_score <= 1.0 else round(l.visual_attention_score, 1) for l in logs]
                }
                df_timeline = pd.DataFrame(timeline_data).set_index("Time (mins)")
                st.subheader("Engagement Timeline (Visual + Audio Fused)")
                st.line_chart(df_timeline)

                # Head Pose Distribution
                st.subheader("Aggregate Head Orientation Proxies")
                avg_forward = np.mean([l.forward_ratio for l in logs]) * 100
                avg_downward = np.mean([l.downward_ratio for l in logs]) * 100
                avg_sideways = np.mean([l.sideways_ratio for l in logs]) * 100

                col_o1, col_o2, col_o3 = st.columns(3)
                col_o1.metric("Forward (Attentive)", f"{round(avg_forward, 1)}%", "Eye on Board")
                col_o2.metric("Downward (Desk/Notes)", f"{round(avg_downward, 1)}%", "Writing / Reading")
                col_o3.metric("Sideways (Turned)", f"{round(avg_sideways, 1)}%", "Distracted / Look-away")

            else:
                st.info("No fine-grained time-series logs recorded yet for this session. Generating synthetic fusion visualization:")
                # Synthetic curve for demonstration
                t = np.linspace(0, 45, 46)
                synthetic_engagement = 75.0 + 15.0 * np.sin(t / 8.0) + np.random.normal(0, 3, len(t))
                synthetic_engagement = np.clip(synthetic_engagement, 40.0, 98.0)
                df_synth = pd.DataFrame({"Time (mins)": t, "Fused Engagement (%)": synthetic_engagement}).set_index("Time (mins)")
                st.line_chart(df_synth)
    finally:
        db.close()

# ---------------------------------------------------------
# 4. Acoustic Analysis & Dynamics Page
# ---------------------------------------------------------
elif page == "🎙️ Acoustic Analysis & Dynamics":
    st.title("🎙️ Classroom Acoustic Dynamics & VAD")
    st.write("Privacy-preserving non-invasive audio analysis (RMS Energy, Zero Crossing Rate, Voice Activity Detection).")

    db = get_db_session()
    try:
        sessions = db.query(ClassroomSession).order_by(ClassroomSession.id.desc()).all()
        if not sessions:
            st.warning("No sessions available.")
        else:
            session_options = {f"Session #{s.id}: {s.title}": s.id for s in sessions}
            selected_label = st.selectbox("Select Session for Audio Dynamics:", list(session_options.keys()))
            selected_sess_id = session_options[selected_label]

            audio_logs = db.query(AudioLog).filter_by(session_id=selected_sess_id).order_by(AudioLog.timestamp_seconds.asc()).all()

            if audio_logs:
                df_audio = pd.DataFrame({
                    "Time (mins)": [round(a.timestamp_seconds / 60, 1) for a in audio_logs],
                    "RMS Energy": [round(a.rms_energy, 4) for a in audio_logs],
                    "ZCR": [round(a.zero_crossing_rate, 4) for a in audio_logs]
                }).set_index("Time (mins)")
                st.subheader("RMS Acoustic Energy Envelope")
                st.area_chart(df_audio[["RMS Energy"]])

                st.subheader("Zero Crossing Rate (Speech vs Noise)")
                st.line_chart(df_audio[["ZCR"]])
            else:
                st.info("No audio wave logs recorded yet for this session. Demonstrating live synthetic envelope:")
                t = np.linspace(0, 30, 31)
                simulated_rms = 0.04 + 0.03 * np.abs(np.sin(t / 4.0)) + np.random.normal(0, 0.005, len(t))
                simulated_rms = np.clip(simulated_rms, 0.01, 0.12)
                df_sim = pd.DataFrame({"Minute": t, "RMS Acoustic Energy": simulated_rms}).set_index("Minute")
                st.area_chart(df_sim)
    finally:
        db.close()

# ---------------------------------------------------------
# 5. AI Pedagogical Insights Page
# ---------------------------------------------------------
elif page == "🤖 AI Pedagogical Insights":
    st.title("🤖 AI-Driven Pedagogical Decision Support")
    st.write("Synthesizes multimodal metrics with Google Gemini and local expert heuristics to optimize classroom pacing.")

    db = get_db_session()
    try:
        sessions = db.query(ClassroomSession).order_by(ClassroomSession.id.desc()).all()
        if not sessions:
            st.warning("No sessions available.")
        else:
            session_options = {f"Session #{s.id}: {s.title}": s.id for s in sessions}
            selected_label = st.selectbox("Select Session to Review Advice:", list(session_options.keys()))
            selected_sess_id = session_options[selected_label]

            suggestions = db.query(TeachingSuggestion).filter_by(session_id=selected_sess_id).all()

            if suggestions:
                st.subheader("Generated Recommendations")
                for s in suggestions:
                    priority_color = "🔴 High" if s.priority == "high" else ("🟡 Medium" if s.priority == "medium" else "🟢 Low")
                    with st.expander(f"{s.category.upper()} - Priority: {priority_color}"):
                        st.markdown(f"**Trigger Metric:** {s.trigger_metric}")
                        st.markdown(f"**Recommendation:**\n{s.suggestion_text}")
                        st.caption(f"Created: {s.created_at}")
            else:
                st.info("No pedagogical recommendations saved for this session yet.")
                if st.button("✨ Generate AI Pedagogical Suggestions Now"):
                    engine = TeachingSuggestionEngine()
                    # Generate rule-based/Gemini suggestions
                    new_suggestions = engine.generate_suggestions(
                        session_id=selected_sess_id,
                        avg_engagement=72.0,
                        avg_visual_att=68.0,
                        avg_audio_energy=0.045,
                        silence_ratio=0.35,
                        inactivity_ratio=0.28
                    )
                    st.success(f"Generated {len(new_suggestions)} pedagogical recommendations!")
                    st.rerun()
    finally:
        db.close()

# ---------------------------------------------------------
# 6. Vision & Attention Tester Page
# ---------------------------------------------------------
elif page == "📷 Vision & Attention Tester":
    st.title("📷 Real-Time Computer Vision & Attention Tester")
    st.write("Test OpenCV face detection, sustained tracking, and head pose orientation on images.")

    uploaded_file = st.file_uploader("Upload an Image (JPG, PNG)", type=["jpg", "jpeg", "png"])
    
    if uploaded_file is not None:
        file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
        frame = cv2.imdecode(file_bytes, 1)

        detector = FaceDetector(min_confidence=0.5)
        pose_estimator = HeadPoseEstimator()

        faces = detector.detect_faces(frame)
        st.write(f"**Faces Detected:** {len(faces)}")

        annotated_frame = frame.copy()
        details = []

        for idx, f in enumerate(faces):
            x, y, w, h = f["box"]
            pose = pose_estimator.estimate_pose(f)
            orientation = pose.get("orientation_label", "Forward (Attentive)")

            # Draw bounding box
            color = (0, 255, 0) if "Forward" in orientation else (0, 165, 255)
            cv2.rectangle(annotated_frame, (x, y), (x + w, y + h), color, 2)
            cv2.putText(
                annotated_frame,
                f"Face #{idx+1}: {orientation}",
                (x, max(20, y - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                color,
                2
            )

            details.append({
                "Face #": idx + 1,
                "Orientation": orientation,
                "Yaw (deg)": round(pose.get("yaw", 0.0), 1),
                "Pitch (deg)": round(pose.get("pitch", 0.0), 1),
                "Roll (deg)": round(pose.get("roll", 0.0), 1)
            })

        # Display result
        col_img1, col_img2 = st.columns([2, 1])
        with col_img1:
            annotated_rgb = cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB)
            st.image(annotated_rgb, caption="Annotated Inference Stream", use_container_width=True)
        with col_img2:
            st.subheader("Facial Geometry")
            if details:
                st.dataframe(pd.DataFrame(details), hide_index=True)
            else:
                st.write("No face orientations detected.")
    else:
        st.info("Upload an image above to run edge computer vision inference.")

# ---------------------------------------------------------
# 7. Model Evaluation Dashboard Page
# ---------------------------------------------------------
elif page == "📈 Model Evaluation":
    st.title("📈 AI Model Evaluation Dashboard")
    st.write("Accuracy, Precision, Recall, F1-Score, and Confusion Matrices for Vision and Audio pipelines.")

    if st.button("🔄 Re-run Live Benchmark"):
        st.cache_data.clear()

    report = run_full_model_evaluation()
    vis = report["vision"]
    aud = report["audio"]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Vision Accuracy", f"{vis['accuracy']}%", f"{vis['inference_ms']} ms")
    col2.metric("Vision Macro F1", f"{vis['f1_score']}%", f"P: {vis['precision']}% | R: {vis['recall']}%")
    col3.metric("Audio Accuracy", f"{aud['accuracy']}%", f"{aud['inference_ms']} ms")
    col4.metric("Audio Macro F1", f"{aud['f1_score']}%", f"P: {aud['precision']}% | R: {aud['recall']}%")

    st.markdown("---")
    c_left, c_right = st.columns(2)

    with c_left:
        st.subheader("Vision Model Confusion Matrix")
        st.caption(vis["model_name"])
        cm_vis = pd.DataFrame(vis["confusion_matrix"], index=vis["labels"], columns=vis["labels"])
        st.dataframe(cm_vis, use_container_width=True)
        st.subheader("Vision Per-Class Metrics (%)")
        st.dataframe(pd.DataFrame(vis["per_class"]), use_container_width=True, hide_index=True)

    with c_right:
        st.subheader("Audio Model Confusion Matrix")
        st.caption(aud["model_name"])
        cm_aud = pd.DataFrame(aud["confusion_matrix"], index=aud["labels"], columns=aud["labels"])
        st.dataframe(cm_aud, use_container_width=True)
        st.subheader("Audio Per-Class Metrics (%)")
        st.dataframe(pd.DataFrame(aud["per_class"]), use_container_width=True, hide_index=True)

# ---------------------------------------------------------
# 8. Security Audit Logs Page
# ---------------------------------------------------------
elif page == "🛡️ Security Audit Logs":
    st.title("🛡️ Database Security & Audit Logs")
    st.write("Tracks login events, attendance overrides, 3-warning auto-removals, and admin actions.")

    get_db_session()
    logs = AuditService.get_logs(limit=200)
    if logs:
        df_logs = pd.DataFrame(logs)[["created_at", "event_type", "actor_username", "actor_role", "target_type", "target_id", "details", "ip_address"]]
        st.dataframe(df_logs, use_container_width=True, hide_index=True)
    else:
        st.info("No audit log events recorded yet.")
