# Multimodal Attendance & Engagement Agent (Aegis Multimodal)

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Flask 3.0+](https://img.shields.io/badge/Flask-3.0+-green.svg)](https://flask.palletsprojects.com/)
[![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-red.svg)](https://opencv.org/)
[![Docker Ready](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![CI Pipeline](https://img.shields.io/badge/CI-GitHub%20Actions-brightgreen?logo=github-actions&logoColor=white)](https://github.com/sp3147139-hub/Multimodal-Attendance-And-Engagement-Agent/actions)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **SmartBridge Capstone Project**  
> An intelligent, privacy-preserving classroom decision-support platform that automates attendance tracking through sustained-presence computer vision, analyzes student engagement using multimodal visual and audio cues, and synthesizes AI-driven pedagogical recommendations.

---

## 1. Executive Summary & Philosophy

Traditional attendance systems rely on manual roll calls or single-frame RFID/biometric scans prone to spoofing, buddy punching, and fleeting false positives. Furthermore, instructors often lack real-time feedback on how effectively a lecture maintains student attention.

The **Multimodal Attendance & Engagement Agent** resolves both challenges:
1. **Automated Attendance Tracking:** Employs computer vision (OpenCV face detection and multi-object centroid/IoU tracking) with a **sustained-presence requirement (>= 3.0s)** to prevent single-frame false detections.
2. **Student Engagement Analysis:** Derives behavioral attention proxies through head-pose orientation estimation (yaw, pitch, roll), natural micro-movement frequency, and inactivity intervals.
3. **Classroom Acoustic Signal Processing:** Extracts non-invasive audio features (RMS energy envelope, Zero-Crossing Rate, adaptive Voice Activity Detection) to detect conversational dynamics (*Teacher Monologue, Active Discussion, Group Buzz, Silence*).
4. **Multimodal Data Fusion:** Combines visual and audio metrics into a unified engagement timeline ($0-100\%$).
5. **AI Teaching Decision Support:** Integrates Google Gemini API (with a seamless local rule-based heuristics fallback) to analyze aggregated metrics and deliver actionable pedagogical recommendations.

> **Ethical & Privacy Mandate:**  
> The system operates as a **decision-support tool for teachers, NOT a punitive surveillance system**. Raw student audio is never recorded or transcribed. Biometric verification requires explicit student consent. Only anonymized, aggregated numerical metrics are sent to AI services.

---

## 2. Visual Showcase & Demo Walkthrough

### Interactive System Interfaces
| Interface | Feature Highlight | Capabilities |
| :--- | :--- | :--- |
| **🎥 Live AI Computer Vision Stream** | Real-time presence, gaze orientation, and phone detection | Tracks multiple students at 30+ FPS, displays sustained presence status, and surfaces non-flickering `⚠️ Warning X/3` banners when students look away or hold prohibited phones. Auto-marks Absent after 3 warnings. |
| **📊 Teacher Analytics Dashboard** | Real-time institutional KPIs and Chart.js trends | Summarizes attendance rates, average engagement, session histories, and one-click session creation. |
| **🎓 Student Self-Service Portal** | Transparent personal ledger & voice assistance | Allows students to inspect attendance records, confidence scores, and warning logs, plus an audio-guided registration flow (`/auth/register`). |
| **📈 Streamlit Executive Dashboard** | Multimodal fusion & acoustic analysis (Activity 6.2) | 6-page exploratory interface with time-series curves, speech formant analysis, AI pedagogical suggestions, and interactive computer vision test bench. |

### Quick 60-Second Video Demonstration Scenario:
1. **Teacher boots lecture**: Navigates to `http://localhost:5000`, logs in as `teacher` (`Teacher@123`), and clicks **Start Live Session**.
2. **Sustained Presence Verification**: The live webcam stream detects face bounding boxes; upon reaching $\ge 3.0$ seconds of continuous presence, the HUD status turns green (`[PRESENT]`).
3. **Attention & Phone Monitoring**:
   - Student looks away from the screen/board or holds a smartphone.
   - A warning banner appears: `⚠️ WARNING 1/3: Not Attentive / Phone Detected`.
   - If 3 warnings accumulate, the student is automatically removed from the live session and marked **Absent** in the database ledger.
4. **Streamlit Analytics**: Running `streamlit run streamlit_app.py` opens `http://localhost:8501`, showing interactive multimodal fusion curves and acoustic dynamic envelopes.

---

## 3. Layered Architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│                             Frontend Layer                             │
│     Bootstrap 5 Dark Cyber Theme • Chart.js Analytics • Video Stream   │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼────────────────────────────────────┐
│                           API Gateway Layer                            │
│     Flask 3.0 REST Routes • Session Auth • RBAC (Admin / Teacher)      │
└───────┬───────────────────────────┬────────────────────────────┬───────┘
        │                           │                            │
┌───────▼──────────────┐  ┌─────────▼───────────────┐  ┌─────────▼───────┐
│  AI Vision Engine    │  │  Acoustic Audio Engine  │  │   Gemini & Rule │
│ • Haar & DNN Face    │  │ • RMS Energy & ZCR      │  │ • Decision      │
│ • Sustained Tracking │  │ • Adaptive VAD          │  │   Support       │
│ • Head Pose & Gaze   │  │ • Interaction Classifier│  │ • Pedagogy Adv. │
└───────┬──────────────┘  └─────────┬───────────────┘  └─────────┬───────┘
        └───────────────────────────┼────────────────────────────┘
                                    │
┌───────────────────────────────────▼────────────────────────────────────┐
│                        Multimodal Fusion Engine                        │
│         Visual (60%) + Audio (40%) Normalized Time-Series Fusion       │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼────────────────────────────────────┐
│                             Storage Layer                              │
│       SQLite3 • SQLAlchemy ORM • Excel/PDF Generated Reports           │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Technology Stack

- **Frontend:** HTML5, CSS3, JavaScript (ES6), Bootstrap 5.3, FontAwesome 6, Chart.js 4.4.
- **Backend:** Python 3.10+, Flask 3.1, Werkzeug.
- **Database & ORM:** SQLite 3, SQLAlchemy 2.0.
- **Computer Vision & Face Tracking:** OpenCV (`cv2`), NumPy.
- **Audio Signal Processing:** Python native `wave`, `struct`, NumPy, SciPy (RMS Energy, ZCR, VAD).
- **AI & Decision Support:** Google Gemini API (`gemini-2.0-flash` / `gemini-1.5-flash`), Local Rule-Based Pedagogical Expert System.
- **Reports & Exporting:** `openpyxl` (Excel), `reportlab` (PDF), Python `csv`.

---

## 4. Key Application Modules

| Module | Features & Capabilities |
| :--- | :--- |
| **1. Authentication & RBAC** | Secure password hashing (Werkzeug SHA-256), session management, role separation (Admin & Teacher). |
| **2. Automated Attendance** | Webcam live MJPEG stream, recorded video upload, multi-face tracking, sustained-presence verification, manual teacher confirmation override. |
| **3. Engagement Analysis** | Head pose estimation (Yaw, Pitch, Roll), orientation categorization (*Forward, Downward/Notes, Sideways*), inactivity ratio, motion velocity. |
| **4. Audio Processing** | Microphone & file analysis, RMS amplitude envelope, Zero Crossing Rate, Voice Activity Detection, interaction state categorization. |
| **5. Multimodal Data Fusion** | 60/40 weighted fusion algorithm, missing modality auto-adjustment, minute-by-minute timeline indexing. |
| **6. AI Teaching Suggestions** | Google Gemini integration with local offline fallback. Pinpoints low engagement windows, pacing advice, active learning activities. |
| **7. Teacher Dashboard** | 6 Overview KPI cards, attendance donut charts, engagement timeline line charts, quick actions. |
| **8. Admin Dashboard** | Roster management, student enrollment with consent checkbox, teacher administration, smart classroom configuration. |
| **9. Reports & Exports** | One-click downloads for CSV, styled multi-sheet Excel workbooks (`.xlsx`), and executive PDF reports (`.pdf`). |
| **10. Student Portal & Audio Registration** | Dedicated student portal (`/students/portal`) showing attendance records, warning counters, and voice-assisted registration (`/auth/register`). |
| **11. Inattention & Phone Warning System** | Real-time gaze/look-away detection and object inference with visual warnings (`⚠️ Warning X/3`); automatic student removal and marking Absent after 3 warnings. |
| **12. Streamlit Dashboard (Activity 6.2)** | Dedicated executive and analytics dashboard with interactive data exploration, acoustic dynamics, and CV tester (`streamlit run streamlit_app.py`). |

---

## 5. Project Directory Structure

```
Multimodal-Attendance-Agent/
│
├── app.py                      # Flask Application factory & routing setup
├── config.py                   # Central configuration & environment loaders
├── run.py                      # Server bootstrap & automatic database seed
├── streamlit_app.py            # Streamlit Dashboard (Activity 6.2)
├── dashboard.py                # Streamlit entrypoint alias
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variables template
├── .env                        # Local configuration
├── README.md                   # Complete documentation
│
├── database/
│   ├── __init__.py
│   ├── db.py                   # SQLAlchemy engine & session management
│   ├── models.py               # Database schemas (User, Student, Session, etc.)
│   └── seed.py                 # Initial demo accounts, classrooms & records
│
├── ai_engine/
│   ├── __init__.py
│   ├── face_detection.py       # OpenCV face detection & landmark localization
│   ├── face_tracking.py        # Multi-object tracker with sustained presence
│   ├── head_pose.py            # Head pose (Yaw, Pitch, Roll) & inactivity
│   ├── audio_processing.py     # RMS, ZCR, VAD & acoustic dynamics
│   ├── engagement_analysis.py  # Visual behavioral proxy evaluation
│   ├── multimodal_fusion.py    # Synchronized multimodal fusion engine
│   ├── gemini_service.py       # Google Gemini API integration
│   └── teaching_suggestions.py # Hybrid AI & local rule-based expert system
│
├── services/
│   ├── __init__.py
│   ├── attendance_service.py   # Roster initialization, updates & overrides
│   ├── student_service.py      # Student & classroom CRUD operations
│   ├── session_service.py      # Live & recorded lecture lifecycle management
│   └── report_service.py       # CSV, Excel, and PDF report generators
│
├── utils/
│   ├── __init__.py
│   ├── video_utils.py          # Video stream generator & synthetic simulator
│   ├── audio_utils.py          # Synthetic lecture audio waveform generator
│   ├── file_utils.py           # Secure file uploads & extensions checker
│   └── validators.py           # Input sanitization and validators
│
├── routes/
│   ├── __init__.py
│   ├── auth.py                 # Login, logout, and access control decorators
│   ├── admin.py                # Admin dashboard, teacher & room management
│   ├── teacher.py              # Teacher dashboard & KPI metrics
│   ├── students.py             # Student roster directory & consent
│   ├── attendance.py           # Live camera feed & attendance monitor
│   ├── sessions.py             # Classroom sessions & upload endpoints
│   ├── analytics.py            # Engagement & audio analytics dashboards
│   ├── reports.py              # Download endpoints for CSV, Excel, PDF
│   └── ai.py                   # AI teaching suggestions & regeneration
│
├── templates/
│   ├── base.html               # Master layout with responsive sidebar
│   ├── login.html              # Dark cyber login with demo credential quick-fill
│   ├── register.html           # Student registration with speech guidance audio
│   ├── student_portal.html     # Dedicated student attendance history & warning ledger
│   ├── admin/
│   │   ├── dashboard.html      # Institutional admin overview
│   │   ├── teachers.html       # Teacher management modal & directory
│   │   ├── classrooms.html     # Smart classroom configurations
│   │   └── students.html       # Student directory & consent toggle
│   ├── teacher/
│   │   ├── dashboard.html      # Teacher KPI overview & Chart.js trends
│   │   ├── sessions.html       # Lecture session manager & upload modal
│   │   └── suggestions.html    # AI pedagogical recommendations
│   ├── attendance/
│   │   ├── monitor.html        # Verified attendance table with override modal
│   │   └── live.html           # Live MJPEG stream with detection bounding boxes
│   ├── analytics/
│   │   ├── engagement.html     # Multimodal fusion timeline & attention distribution
│   │   └── audio.html          # Acoustic energy (RMS) & ZCR graphs
│   └── reports/
│       └── index.html          # Export center with instant download links
│
├── static/
│   ├── css/
│   │   └── style.css           # Premium dark SaaS stylesheet
│   └── js/
│       └── main.js             # Client-side helpers and tooltips
│
├── uploads/                    # Local storage for videos, audio & student photos
├── generated_reports/          # Exported PDF and Excel files
├── tests/
│   ├── test_app.py             # 9 Comprehensive unit & AI engine tests
│   └── test_routes.py          # End-to-end HTTP route tests
└── instance/
    └── attendance_agent.db     # SQLite production database
```

---

## 6. Installation & Execution Guide

### Prerequisites
- Python 3.10, 3.11, 3.12, or 3.13
- A modern web browser (Google Chrome, Microsoft Edge, Firefox)
- Webcam and microphone (optional; the app contains high-fidelity simulated demo modes)

### Step 1: Clone or Navigate to Project Directory
```powershell
cd c:\Users\Suhas\Downloads\Multimodal-Attendance-Agent
```

### Step 2: Install Dependencies
```powershell
pip install -r requirements.txt
```

### Step 3: Configure Environment Variables (Optional)
A pre-configured `.env` file is included out-of-the-box. To enable Google Gemini AI cloud suggestions, add your free Gemini API key:
```ini
SECRET_KEY=multimodal-attendance-secret-key-2026-secure
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.0-flash
SUSTAINED_PRESENCE_SECONDS=3.0
FACE_CONFIDENCE_THRESHOLD=0.60
```
*(Note: If `GEMINI_API_KEY` is omitted, the application runs 100% offline using the built-in local rule-based expert system).*

### Step 4: Run the Application
```powershell
python run.py
```

The database initializes and seeds automatically. Open your browser and navigate to:
```
http://127.0.0.1:5000
```

### Step 5: Launch Optional Streamlit Dashboard (Activity 6.2)
To launch the optional Streamlit interactive analytical dashboard:
```powershell
streamlit run streamlit_app.py
```
*(Or alternatively: `streamlit run dashboard.py`)*

The Streamlit dashboard will open at:
```
http://localhost:8501
```
It features executive KPI cards, session attendance exploration with CSV export, multimodal engagement fusion timelines, acoustic dynamics envelopes, AI pedagogical suggestion generation, and a computer vision attention tester.

### Step 6: Run with Docker & Docker Compose
Both the Flask application and Streamlit dashboard can be launched in isolated containers with a single command:
```powershell
docker-compose up --build
```
- **Core Flask Application**: `http://localhost:5000`
- **Streamlit Analytics Dashboard**: `http://localhost:8501`
- **Persistent Data**: SQLite database and uploads are preserved in named Docker volumes (`app_data`, `app_uploads`, `app_reports`).

### Step 7: One-Click Cloud Demo Deployment
The repository is pre-configured for instant cloud deployment so recruiters can test the live app:
- **Render (Flask + Streamlit)**: Connect this GitHub repository in Render as a **Blueprint** — [`render.yaml`](render.yaml) automatically provisions both `aegis-multimodal-web` (via [`wsgi.py`](wsgi.py) + `gunicorn`) and `aegis-multimodal-streamlit` with auto-generated `SECRET_KEY` and seeded demo accounts.
- **Railway / Heroku**: Uses [`Procfile`](Procfile) (`gunicorn wsgi:app`) out-of-the-box.
- **Streamlit Community Cloud**: Point directly to `streamlit_app.py` (uses [`packages.txt`](packages.txt) for OpenCV system libraries and auto-seeds SQLite on boot).

---

## 7. Demo Accounts & Credentials

The application includes pre-configured role-based demo accounts:

| Role | Username / Identifier | Password | Primary Capabilities |
| :--- | :--- | :--- | :--- |
| **Administrator** | `admin` *(or `admin@multimodal.ai`)* | `Admin@123` | Manage faculty, enroll students, configure smart classrooms, institutional audit. |
| **Teacher** | `teacher` *(or `teacher@multimodal.ai`)* | `Teacher@123` | Start live sessions, monitor webcam, view multimodal engagement, download reports, AI advice. |
| **Student** | `STU-001` *(or `alex.turner@student.edu`)* | `Student@123` | Self-service student portal, live session attendance history, warning counters, and voice registration. |

*(The login page features 1-click credential quick-fill buttons for instant access).*

---

## 8. Testing Suite

The repository includes a comprehensive, automated test suite covering all modules:

### Run Core AI Engine, Security & Audit Tests:
```powershell
python -m unittest discover tests -v
```
- [`tests/test_app.py`](tests/test_app.py): Core DB, AI vision, audio, fusion, and report generation tests.
- [`tests/test_attendance_monitoring.py`](tests/test_attendance_monitoring.py): Attention warnings, auto-removal, biometric identity verification, and spectral audio validation.
- [`tests/test_routes.py`](tests/test_routes.py): End-to-end teacher and admin route coverage.
- [`tests/test_security.py`](tests/test_security.py): Unauthorized access blocking, RBAC isolation (Student vs. Teacher vs. Admin), idle session expiry, file upload extension/traversal validation, database audit logs, and model evaluation API.
**Test Coverage:**
- `test_01_database_and_seed_users`: Verifies admin, teacher, student seed records.
- `test_02_auth_endpoints`: Verifies password checking, session tokens, and route protection.
- `test_03_computer_vision_face_detection`: Tests OpenCV cascade detection & landmark geometry.
- `test_04_sustained_presence_tracker`: Asserts single-frame flashes are rejected and >= 3.0s presence is verified.
- `test_05_head_pose_estimation`: Tests Yaw, Pitch, Roll calculation and attention orientation.
- `test_06_audio_processing_engine`: Validates RMS amplitude, ZCR, and VAD extraction.
- `test_07_multimodal_fusion_engine`: Asserts weighted audio-visual calculation accuracy.
- `test_08_teaching_suggestions_engine`: Tests AI pedagogical rule heuristics and output schemas.
- `test_09_report_generation`: Validates generation of valid CSV, Excel (.xlsx), and PDF (.pdf) files.

### Run End-to-End Route Tests:
```powershell
python -m unittest tests/test_routes.py
```
Verifies that all 13 frontend pages and dashboards return `HTTP 200 OK`.

---

## 9. Privacy, Security & Ethical Compliance

1. **Local-First Architecture:** Video and audio processing occurs entirely within the host memory. No raw video frames or voice recordings are uploaded to the cloud.
2. **Explicit Consent Flag:** Each student profile includes a `biometric_consent` boolean. If a student opts out, automated face matching is disabled and the teacher can confirm attendance manually.
3. **No Biometric Speaker ID:** Audio processing extracts only energy envelopes and zero-crossing frequencies to detect room acoustic activity; voiceprints and speech-to-text transcriptions are not performed.
4. **Non-Punitive Decision Support:** AI recommendations are designed to coach instructors on pacing and active learning methods. The agent is explicitly prohibited from assigning grades or automatic disciplinary penalties.

---

## 10. SmartBridge Project Submission Checklist

- [x] Complete working full-stack web application with responsive dark UI
- [x] Computer vision module with OpenCV face detection & sustained-presence tracking
- [x] Acoustic processing module with RMS energy, ZCR, and adaptive VAD
- [x] Multimodal fusion engine combining visual and audio indicators
- [x] Gemini API service with robust offline local rule-based fallback
- [x] Role-based dashboards for Administrator and Teacher
- [x] Instant report generation in CSV, Excel (`.xlsx`), and PDF (`.pdf`) formats
- [x] Synthetic demo simulation mode for testing without a physical classroom
- [x] Automated test suite passing 100% of tests
- [x] Complete installation and execution documentation
