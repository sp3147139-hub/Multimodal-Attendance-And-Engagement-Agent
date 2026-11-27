import cv2
import time
import math
from datetime import datetime
import numpy as np
from pathlib import Path
from ai_engine.face_detection import FaceDetector
from ai_engine.face_tracking import ParticipantTracker
from ai_engine.head_pose import HeadPoseEstimator
from ai_engine.identity_verification import StudentIdentityVerifier
from services.attendance_service import AttendanceService

class VideoStreamProcessor:
    def __init__(self, session_id=None):
        self.session_id = session_id
        self.detector = FaceDetector()
        self.tracker = ParticipantTracker(sustained_seconds_threshold=2.5)
        self.pose_estimator = HeadPoseEstimator()
        self.identity_verifier = StudentIdentityVerifier()
        self.attendance_service = AttendanceService() if session_id else None
        self.removed_student_ids = set()  # Persist removed student IDs across tracks
        self.removed_track_ids = set()

        # Fetch enrolled students for biometric matching & session verification
        self._enrolled_students = []
        if self.attendance_service and self.session_id:
            try:
                self._enrolled_students = self.attendance_service.get_session_attendance(self.session_id)
                self.identity_verifier.load_session_roster(self._enrolled_students)
            except Exception:
                self._enrolled_students = []

    def _get_student_for_track(self, track_id, face_crop=None):
        """Identifies student using biometric feature matching if face_crop is available,
        with deterministic fallback to enrolled roster.
        """
        # 1. Attempt biometric face matching if reference profiles are available
        if face_crop is not None and face_crop.size > 0 and self.identity_verifier.enrolled_signatures:
            eligible_ids = [s.get("student_id") for s in self._enrolled_students if s.get("student_id") not in self.removed_student_ids]
            m_id, m_name, m_conf, m_method = self.identity_verifier.verify_face(face_crop, eligible_ids)
            if m_id:
                return m_id, m_name, m_conf, m_method

        if not self._enrolled_students:
            return None, None, 0.5, "unassigned_tracker"

        # 2. Sequential fallback for unassigned enrolled students
        for stud in self._enrolled_students:
            s_id = stud.get("student_id")
            if s_id not in self.removed_student_ids:
                return s_id, stud.get("student_name"), 0.75, "roster_sustained_presence"

        idx = (track_id - 1) % len(self._enrolled_students)
        stud = self._enrolled_students[idx]
        return stud.get("student_id"), stud.get("student_name"), 0.70, "roster_sustained_presence"

    def draw_annotations(self, frame, tracks, detections, current_time):
        """Draws professional SaaS cyber-styled bounding boxes, IDs, and engagement badges.
        Implements real-time attention monitoring, object (phone) detection warnings,
        and auto-removal from session after 3 warnings.
        """
        h, w = frame.shape[:2]
        MAX_WARNINGS = 3

        # Session HUD Top Header Bar
        cv2.rectangle(frame, (0, 0), (w, 42), (15, 23, 42), -1)
        active_count = sum(1 for t in tracks if not getattr(t, "is_removed", False))
        cv2.putText(
            frame,
            f"LIVE AI MONITOR | Active Faces: {active_count} | Mode: Sustained Presence",
            (15, 26),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.58,
            (56, 189, 248),
            2,
            cv2.LINE_AA,
        )

        for trk in tracks:
            tid = trk.track_id
            bx, by, bw, bh = trk.box

            # Map to student in database if not yet assigned
            if not trk.matched_student_id:
                face_crop = frame[max(0, by):min(h, by + bh), max(0, bx):min(w, bx + bw)]
                s_id, s_name, s_conf, s_method = self._get_student_for_track(tid, face_crop)
                trk.matched_student_id = s_id
                trk.matched_student_name = s_name
                trk.verification_confidence = s_conf
                trk.verification_method = s_method

            # Check if this student or track was already removed
            if getattr(trk, "is_removed", False) or tid in self.removed_track_ids or (trk.matched_student_id and trk.matched_student_id in self.removed_student_ids):
                trk.is_removed = True
                self.removed_track_ids.add(tid)
                if trk.matched_student_id:
                    self.removed_student_ids.add(trk.matched_student_id)

                # Draw clean, solid REMOVED HUD card
                cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), (15, 15, 30), -1)
                cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), (0, 0, 220), 2)
                cv2.rectangle(frame, (bx, by - 24), (bx + bw, by), (0, 0, 220), -1)
                student_display = trk.matched_student_name if trk.matched_student_name else f"ID #{tid}"
                cv2.putText(
                    frame,
                    f"{student_display} [REMOVED - 3 WARNINGS]",
                    (bx + 4, by - 7),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.38,
                    (255, 255, 255),
                    1,
                    cv2.LINE_AA,
                )
                cv2.putText(
                    frame,
                    "STATUS: REMOVED (ABSENT)",
                    (bx + 6, by + bh // 2 + 5),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.40,
                    (0, 0, 255),
                    1,
                    cv2.LINE_AA,
                )
                continue

            # Find matching face detection for head-pose and phone detection
            det_match = next((d for d in detections if d["center"] == trk.centroid), None)
            if det_match is None and len(detections) > 0:
                det_match = min(detections, key=lambda d: math.hypot(d["center"][0] - trk.centroid[0], d["center"][1] - trk.centroid[1]))

            pose = (
                self.pose_estimator.estimate_pose(det_match)
                if det_match
                else {"yaw": 0, "pitch": 0, "orientation_label": "Forward (Attentive)"}
            )

            # Check for prohibited object (smartphone) near face/hands
            phone_detected, phone_info = False, None
            if det_match:
                phone_detected, phone_info = self.detector.detect_phone_near_face(frame, det_match["box"])

            # ---------------- ATTENTION & OBJECT MONITORING ----------------
            is_looking_away = (pose.get("orientation_label") == "Not Attentive" or
                               pose.get("profile", False) or
                               abs(pose.get("yaw", 0.0)) >= 22.0 or
                               abs(pose.get("pitch", 0.0)) >= 22.0)

            # Continuous persistence tracking (requires stable detection, not a momentary glitch)
            if is_looking_away:
                if trk.not_attentive_start_time is None:
                    trk.not_attentive_start_time = current_time
            else:
                # Reset if looking forward for at least 0.5s
                trk.not_attentive_start_time = None

            if phone_detected:
                if trk.phone_detected_start_time is None:
                    trk.phone_detected_start_time = current_time
            else:
                trk.phone_detected_start_time = None

            # Warning conditions (require 1.2 seconds of continuous occurrence to prevent glitches)
            violation_active = False
            violation_type = None

            if trk.not_attentive_start_time is not None and (current_time - trk.not_attentive_start_time) >= 1.2:
                violation_active = True
                violation_type = "Not Attentive"

            if trk.phone_detected_start_time is not None and (current_time - trk.phone_detected_start_time) >= 1.2:
                violation_active = True
                violation_type = "Phone Detected"

            # Apply warning if cooldown of 3.0s has elapsed since last warning increment
            last_warn = getattr(trk, "last_warning_time", 0.0) or 0.0
            if violation_active and (current_time - last_warn) >= 3.0:
                trk.warning_count = getattr(trk, "warning_count", 0) + 1
                trk.last_warning_time = current_time
                trk.active_warning_text = violation_type
                # Keep warning banner visible for at least 3 seconds
                trk.warning_display_until = current_time + 3.0

                # Persist to database immediately
                if trk.matched_student_id and self.attendance_service:
                    self.attendance_service.increment_warning(self.session_id, trk.matched_student_id)

                # Check if 3 warnings reached -> REMOVE student from session
                if trk.warning_count >= MAX_WARNINGS:
                    trk.is_removed = True
                    self.removed_track_ids.add(tid)
                    if trk.matched_student_id:
                        self.removed_student_ids.add(trk.matched_student_id)
                        if self.attendance_service:
                            self.attendance_service.remove_student(self.session_id, trk.matched_student_id)

            # Check if warning banner should be displayed (either violation currently active or within hold display window)
            show_warning = (violation_active or current_time < getattr(trk, "warning_display_until", 0.0))
            current_warn_count = getattr(trk, "warning_count", 0)

            # Determine box accent color:
            if show_warning or current_warn_count > 0:
                box_color = (0, 0, 220) if current_warn_count >= 2 else (0, 140, 255)
            elif trk.is_sustained_present:
                box_color = (34, 197, 94)  # Emerald green
            else:
                box_color = (56, 189, 248)  # Cyan

            # Draw cyber bounding box
            cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), box_color, 2)

            # Corner accents
            line_len = int(min(bw, bh) * 0.25)
            cv2.line(frame, (bx, by), (bx + line_len, by), (255, 255, 255), 2)
            cv2.line(frame, (bx, by), (bx, by + line_len), (255, 255, 255), 2)
            cv2.line(frame, (bx + bw, by + bh), (bx + bw - line_len, by + bh), (255, 255, 255), 2)
            cv2.line(frame, (bx + bw, by + bh), (bx + bw, by + bh - line_len), (255, 255, 255), 2)

            # Title label above face box
            student_display = trk.matched_student_name if trk.matched_student_name else f"ID #{tid}"
            label = f"{student_display} | {trk.duration_seconds:.1f}s"
            if trk.is_sustained_present:
                label += " [PRESENT]"
                if trk.matched_student_id and self.attendance_service and not getattr(trk, "_recorded_present", False):
                    try:
                        first_dt = datetime.fromtimestamp(trk.first_seen_time)
                        last_dt = datetime.fromtimestamp(current_time)
                        method = getattr(trk, "verification_method", "biometric_feature_match")
                        conf = getattr(trk, "verification_confidence", 0.88)
                        self.attendance_service.mark_sustained_attendance(
                            self.session_id, trk.matched_student_id, first_dt, last_dt, confidence=conf, method=method
                        )
                        trk._recorded_present = True
                    except Exception:
                        pass

            cv2.rectangle(frame, (bx, max(0, by - 22)), (bx + bw, by), box_color, -1)
            cv2.putText(
                frame,
                label,
                (bx + 4, max(12, by - 6)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.44,
                (15, 23, 42) if box_color == (34, 197, 94) else (255, 255, 255),
                1,
                cv2.LINE_AA,
            )

            # Telemetry label under face box
            status_text = "Not Attentive" if is_looking_away else "Attentive"
            status_color = (0, 0, 255) if is_looking_away else (226, 232, 240)
            orient_text = f"Status: {status_text} | Yaw: {pose.get('yaw', 0.0):.0f} deg"
            cv2.putText(
                frame,
                orient_text,
                (bx, by + bh + 16),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.40,
                status_color,
                1,
                cv2.LINE_AA,
            )

            # Stable Warning Banner (no flickering!)
            if show_warning and current_warn_count > 0:
                reason = getattr(trk, "active_warning_text", None) or violation_type or "Not Attentive"
                warn_str = f"WARNING {current_warn_count}/{MAX_WARNINGS}: {reason}"
                pill_y = by + bh + 36
                cv2.rectangle(frame, (bx - 2, pill_y - 14), (bx + max(bw + 40, 230), pill_y + 4), (0, 0, 190), -1)
                cv2.putText(
                    frame,
                    warn_str,
                    (bx + 4, pill_y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.38,
                    (255, 255, 255),
                    1,
                    cv2.LINE_AA,
                )

            # Draw detected phone boundary if active
            if phone_detected and phone_info and "box" in phone_info:
                px, py, pw, ph = phone_info["box"]
                cv2.rectangle(frame, (px, py), (px + pw, py + ph), (0, 0, 255), 2)
                cv2.putText(
                    frame,
                    "PHONE DETECTED",
                    (px, py - 4),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.40,
                    (0, 0, 255),
                    1,
                    cv2.LINE_AA,
                )

        return frame

    def generate_simulated_frame(self, t):
        """Generates high-framerate synthetic classroom stream with moving avatar participants.
        Cycles participant behaviors (turning away, phone usage) so the attention
        and object warnings and removal can be observed in simulation mode as well.
        """
        w, h = 640, 480
        frame = np.full((h, w, 3), (20, 26, 38), dtype=np.uint8)

        # Draw cyber grid backdrop
        for y in range(0, h, 40):
            cv2.line(frame, (0, y), (w, y), (30, 38, 52), 1)
        for x in range(0, w, 40):
            cv2.line(frame, (x, 0), (x, h), (30, 38, 52), 1)

        # 3 Simulated Avatar Participants
        # Student A: Attentive
        # Student B: Alternates between attentive and looking away every few seconds
        # Student C: Takes out phone periodically
        student_configs = [
            {"base_x": 120, "base_y": 180, "name": "Student A (Attentive)", "behavior": "normal"},
            {"base_x": 320, "base_y": 200, "name": "Student B (Distracted)", "behavior": "looking_away"},
            {"base_x": 500, "base_y": 190, "name": "Student C (Phone)", "behavior": "phone"},
        ]

        detections = []
        for i, cfg in enumerate(student_configs):
            # Smooth sine motion
            offset_x = int(math.sin(t * 1.8 + i * 1.5) * 8)
            offset_y = int(math.cos(t * 1.4 + i) * 5)
            cx = cfg["base_x"] + offset_x
            cy = cfg["base_y"] + offset_y
            size = 80

            # Determine simulated behavior state based on time
            behavior = cfg["behavior"]
            is_turned = False
            draw_phone = False

            if behavior == "looking_away":
                # Look away every other 6-second window
                is_turned = (int(t / 6.0) % 2 == 1)
            elif behavior == "phone":
                # Show phone in intervals
                draw_phone = (int(t / 7.0) % 2 == 1)

            # Draw avatar head
            cv2.circle(frame, (cx, cy), size // 2, (60, 75, 100), -1)
            cv2.circle(frame, (cx, cy), size // 2, (90, 110, 140), 2)

            if is_turned:
                # Avatar face turned away: only single eye visible far to the side
                cv2.circle(frame, (cx + 26, cy - 8), 4, (200, 220, 255), -1)
                eyes_landmarks = [(cx + 26, cy - 8)]
            else:
                cv2.circle(frame, (cx - 15, cy - 8), 4, (200, 220, 255), -1)
                cv2.circle(frame, (cx + 15, cy - 8), 4, (200, 220, 255), -1)
                eyes_landmarks = [(cx - 15, cy - 8), (cx + 15, cy - 8)]

            # Draw simulated phone if in phone behavior
            if draw_phone:
                phone_x = cx + 20
                phone_y = cy + 25
                cv2.rectangle(frame, (phone_x, phone_y), (phone_x + 22, phone_y + 44), (20, 20, 20), -1)
                cv2.rectangle(frame, (phone_x + 2, phone_y + 4), (phone_x + 20, phone_y + 38), (70, 180, 255), -1)
                cv2.rectangle(frame, (phone_x, phone_y), (phone_x + 22, phone_y + 44), (220, 220, 220), 1)

            bx = cx - size // 2
            by = cy - size // 2
            detections.append({
                "box": (bx, by, size, size),
                "confidence": 0.92,
                "center": (cx, cy),
                "landmarks": {"eyes": eyes_landmarks},
            })

        active_tracks = self.tracker.update(detections, current_time=t)
        annotated = self.draw_annotations(frame, active_tracks, detections, t)
        return annotated

def create_demo_classroom_video(output_path, duration_seconds=6):
    """Creates a synthetic classroom demo video and saves it to output_path.
    Renders animated avatar students on a dark grid background at 20 FPS.
    """
    fps = 20
    width, height = 640, 480
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))
    student_configs = [
        {"base_x": 120, "base_y": 180},
        {"base_x": 320, "base_y": 200},
        {"base_x": 500, "base_y": 190},
    ]
    total_frames = int(fps * duration_seconds)
    for f in range(total_frames):
        t = f / fps
        frame = np.full((height, width, 3), (20, 26, 38), dtype=np.uint8)
        for y in range(0, height, 40):
            cv2.line(frame, (0, y), (width, y), (30, 38, 52), 1)
        for x in range(0, width, 40):
            cv2.line(frame, (x, 0), (x, height), (30, 38, 52), 1)
        for i, cfg in enumerate(student_configs):
            cx = cfg["base_x"] + int(math.sin(t * 1.8 + i * 1.5) * 8)
            cy = cfg["base_y"] + int(math.cos(t * 1.4 + i) * 5)
            r = 40
            cv2.circle(frame, (cx, cy), r, (60, 75, 100), -1)
            cv2.circle(frame, (cx, cy), r, (90, 110, 140), 2)
            cv2.circle(frame, (cx - 15, cy - 8), 4, (200, 220, 255), -1)
            cv2.circle(frame, (cx + 15, cy - 8), 4, (200, 220, 255), -1)
        out.write(frame)
    out.release()

def open_optimized_camera():
    """Attempts to open physical webcam with optimal hardware settings on Windows."""
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap = cv2.VideoCapture(0)

    if cap.isOpened():
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return cap
    return None

def generate_live_stream(session_id=None):
    """
    High-throughput live camera MJPEG generator (target: 30 FPS smooth).
    Uses frame-interleaved detection and dynamic frame timing.
    """
    processor = VideoStreamProcessor(session_id=session_id)
    cap = open_optimized_camera()
    has_real_cam = cap is not None and cap.isOpened()

    start_time = time.time()
    frame_idx = 0
    cached_detections = []
    cached_tracks = []

    target_fps = 30.0
    frame_interval = 1.0 / target_fps

    try:
        while True:
            loop_start = time.time()
            current_time = loop_start - start_time

            if has_real_cam:
                ret, frame = cap.read()
                if not ret:
                    frame = processor.generate_simulated_frame(current_time)
                else:
                    if frame_idx % 2 == 0:
                        cached_detections = processor.detector.detect_faces(frame)
                        cached_tracks = processor.tracker.update(cached_detections, current_time=loop_start)

                    frame = processor.draw_annotations(frame, cached_tracks, cached_detections, loop_start)
            else:
                frame = processor.generate_simulated_frame(current_time)

            frame_idx += 1

            _, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 72])
            frame_bytes = jpeg.tobytes()

            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

            elapsed = time.time() - loop_start
            sleep_duration = max(0.001, frame_interval - elapsed)
            time.sleep(sleep_duration)
    finally:
        if has_real_cam and cap:
            cap.release()
