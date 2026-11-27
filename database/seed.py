import sys
from pathlib import Path

# Add project root to path for standalone execution
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import json
import random
from datetime import datetime, timedelta, timezone
from database.db import SessionLocal, init_db
from database.models import User, Classroom, Student, ClassroomSession, AttendanceRecord, EngagementLog, AudioLog, TeachingSuggestion

def seed_database():
    init_db()
    db = SessionLocal()
    
    # Check if admin already exists
    existing_admin = db.query(User).filter_by(username="admin").first()
    if existing_admin:
        print("[*] Database already initialized with seed data.")
        db.close()
        return

    print("[+] Seeding default users (Admin & Teacher)...")
    admin = User(
        username="admin",
        email="admin@multimodal.ai",
        role="admin",
        full_name="Dr. Eleanor Vance (Administrator)",
        department="Academic Administration"
    )
    admin.set_password("Admin@123")
    db.add(admin)

    teacher = User(
        username="teacher",
        email="teacher@multimodal.ai",
        role="teacher",
        full_name="Prof. David Chen",
        department="Computer Science & AI"
    )
    teacher.set_password("Teacher@123")
    db.add(teacher)
    db.commit()

    print("[+] Seeding Classrooms...")
    cr1 = Classroom(
        name="Room 301 - AI & Computer Vision Lab",
        code="CS-301",
        capacity=45,
        description="Equipped with overhead HD cameras, directional boundary microphones, and GPU edge nodes."
    )
    cr2 = Classroom(
        name="Hall B - Intelligent Systems Auditorium",
        code="CS-102",
        capacity=60,
        description="Auditorium styled smart hall with acoustic dampening and multi-angle camera arrays."
    )
    db.add_all([cr1, cr2])
    db.commit()

    print("[+] Seeding Enrolled Students with consent flags...")
    students_data = [
        ("STU-001", "Aarav Sharma", "aarav.sharma@campus.edu", "Male", True),
        ("STU-002", "Diya Patel", "diya.patel@campus.edu", "Female", True),
        ("STU-003", "Rohan Verma", "rohan.verma@campus.edu", "Male", True),
        ("STU-004", "Ananya Iyer", "ananya.iyer@campus.edu", "Female", True),
        ("STU-005", "Priya Nair", "priya.nair@campus.edu", "Female", True),
        ("STU-006", "Siddharth Rao", "siddharth.rao@campus.edu", "Male", True),
        ("STU-007", "Tanvi Kulkarni", "tanvi.kulkarni@campus.edu", "Female", True),
        ("STU-008", "Vikram Joshi", "vikram.joshi@campus.edu", "Male", False),
        ("STU-009", "Meera Sen", "meera.sen@campus.edu", "Female", True),
        ("STU-010", "Aditya Reddy", "aditya.reddy@campus.edu", "Male", True)
    ]

    enrolled_students = []
    for sid, name, email, gender, consent in students_data:
        student = Student(
            student_id=sid,
            full_name=name,
            email=email,
            gender=gender,
            classroom_id=cr1.id,
            biometric_consent=consent,
            is_active=True
        )
        student.set_password("Student@123")
        db.add(student)
        enrolled_students.append(student)
    db.commit()

    print("[+] Seeding Classroom Sessions with Multimodal Analytics & Attendance...")
    start_time = datetime.now(timezone.utc) - timedelta(hours=2)
    end_time = datetime.now(timezone.utc) - timedelta(hours=1)

    completed_session = ClassroomSession(
        title="Lecture 4: Deep Neural Architectures & Attention Mechanisms",
        course_code="CS-402",
        classroom_id=cr1.id,
        teacher_id=teacher.id,
        start_time=start_time,
        end_time=end_time,
        status="completed",
        video_source="uploads/videos/sample_lecture_sim.mp4",
        audio_source="uploads/audio/sample_lecture_audio.wav",
        avg_engagement_score=78.5,
        total_students_enrolled=10,
        total_present=8,
        notes="High interaction during practical demonstration; attention dropped slightly during mathematical derivations."
    )
    db.add(completed_session)
    db.commit()

    # Active session for live demo
    active_session = ClassroomSession(
        title="Live Lab: Computer Vision Inference & Face Analysis",
        course_code="CS-405L",
        classroom_id=cr1.id,
        teacher_id=teacher.id,
        start_time=datetime.now(timezone.utc) - timedelta(minutes=15),
        end_time=None,
        status="active",
        video_source="webcam",
        audio_source="microphone",
        avg_engagement_score=84.2,
        total_students_enrolled=10,
        total_present=7,
        notes="Currently running live detection and engagement monitoring."
    )
    db.add(active_session)
    db.commit()

    # Seed Attendance Records for completed session
    statuses = ["Present", "Present", "Present", "Present", "Late", "Present", "Present", "Present", "Absent", "Excused"]
    for i, student in enumerate(enrolled_students):
        stat = statuses[i]
        first_seen = start_time + timedelta(minutes=3 if stat == "Present" else (18 if stat == "Late" else 0))
        last_seen = end_time - timedelta(minutes=random.randint(0, 4)) if stat in ["Present", "Late"] else None
        duration = (last_seen - first_seen).total_seconds() if (last_seen and first_seen) else 0.0

        att = AttendanceRecord(
            session_id=completed_session.id,
            student_id=student.id,
            status=stat,
            first_seen_time=first_seen if stat in ["Present", "Late"] else None,
            last_seen_time=last_seen if stat in ["Present", "Late"] else None,
            duration_seconds=duration,
            detection_confidence=0.92 if stat in ["Present", "Late"] else 0.0,
            verification_method="face_sustained" if student.biometric_consent and stat in ["Present", "Late"] else "manual_confirmation",
            is_manual_override=False,
            teacher_notes="Verified via camera" if stat in ["Present", "Late"] else ("Medical leave notice approved" if stat == "Excused" else "Unexcused absence")
        )
        db.add(att)

    # Attendance for active session
    for i, student in enumerate(enrolled_students[:7]):
        att_active = AttendanceRecord(
            session_id=active_session.id,
            student_id=student.id,
            status="Present",
            first_seen_time=datetime.now(timezone.utc) - timedelta(minutes=14),
            last_seen_time=datetime.now(timezone.utc),
            duration_seconds=840.0,
            detection_confidence=0.88,
            verification_method="face_sustained" if student.biometric_consent else "manual_confirmation",
            teacher_notes="Active in live session"
        )
        db.add(att_active)

    # Seed 12 intervals of Engagement & Audio Logs (representing a 60 min session sampled every 5 min)
    timestamps = [i * 300 for i in range(12)]  # 0, 300, 600, ... 3300 sec
    # Simulated pattern: high start, dip around 25-35 min, recovery towards the end
    visual_scores = [85, 88, 84, 82, 63, 58, 62, 74, 86, 89, 82, 80]
    audio_scores =  [75, 82, 80, 78, 50, 48, 55, 80, 90, 88, 85, 76]
    interaction_types = ["Teacher Monologue", "Active Discussion", "Teacher Monologue", "Teacher Monologue",
                         "Silent", "Silent", "Teacher Monologue", "Active Discussion", "Group Buzz", "Active Discussion", "Teacher Monologue", "Active Discussion"]

    for t_sec, v_score, a_score, inter_lvl in zip(timestamps, visual_scores, audio_scores, interaction_types):
        c_score = (v_score * 0.6) + (a_score * 0.4)
        cat = "High Engagement" if c_score >= 75 else ("Moderate Engagement" if c_score >= 60 else "Low Observable Engagement")
        
        eng_log = EngagementLog(
            session_id=completed_session.id,
            timestamp_offset=t_sec,
            visual_score=v_score,
            audio_score=a_score,
            combined_score=c_score,
            category=cat,
            faces_detected_count=random.randint(7, 9),
            avg_yaw=random.uniform(-8.0, 8.0),
            avg_pitch=random.uniform(-5.0, 6.0),
            movement_index=random.uniform(0.12, 0.45),
            inactivity_ratio=0.15 if c_score > 70 else 0.42
        )
        db.add(eng_log)

        aud_log = AudioLog(
            session_id=completed_session.id,
            timestamp_offset=t_sec,
            rms_energy=0.035 if inter_lvl != "Silent" else 0.005,
            zero_crossing_rate=0.08 if inter_lvl != "Silent" else 0.015,
            voice_activity=(inter_lvl != "Silent"),
            speech_duration=180.0 if inter_lvl == "Active Discussion" else (240.0 if inter_lvl == "Teacher Monologue" else 40.0),
            silence_duration=120.0 if inter_lvl == "Active Discussion" else (60.0 if inter_lvl == "Teacher Monologue" else 260.0),
            interaction_level=inter_lvl
        )
        db.add(aud_log)

    # Seed AI Teaching Suggestions for completed session
    suggestion = TeachingSuggestion(
        session_id=completed_session.id,
        generated_by="gemini-2.0-flash",
        low_engagement_intervals=json.dumps(["20:00 - 35:00 (Minutes 20 to 35)"]),
        overall_feedback="Overall classroom engagement was solid (78.5%), with positive student presence and healthy interactive discussion during lab demonstrations. However, a noticeable 15-minute lull occurred midway during the theoretical math proofs.",
        actionable_recommendations=json.dumps([
            "Break lengthy theoretical explanations at the 20-minute mark with a quick 2-minute peer think-pair-share.",
            "Use live interactive polling or cold-calling gentle comprehension checks when head-movement and voice activity drop below threshold.",
            "Re-orient slides with concrete code snippets or architectural visual diagrams right after introducing complex equations."
        ]),
        suggested_activities="Interactive Live Code Debugging, Think-Pair-Share on Attention Weights, 60-Second Student Recap Challenge.",
        pacing_advice="Maintain the brisk pace of demonstrations, but introduce interactive micro-checkpoints every 15-18 minutes to keep cognitive load balanced."
    )
    db.add(suggestion)
    db.commit()
    db.close()
    print("[✓] Seed script finished successfully!")

if __name__ == "__main__":
    seed_database()
