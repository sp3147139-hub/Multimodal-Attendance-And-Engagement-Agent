import cv2
import time
import math
import numpy as np
from pathlib import Path
from ai_engine.face_detection import FaceDetector
from ai_engine.face_tracking import ParticipantTracker
from ai_engine.head_pose import HeadPoseEstimator
from services.attendance_service import AttendanceService

class VideoStreamProcessor:
    def __init__(self, session_id=None):
        self.session_id = session_id
        self.detector = FaceDetector()
        self.tracker = ParticipantTracker(sustained_seconds_threshold=2.5)
        self.pose_estimator = HeadPoseEstimator()
        self.attendance_service = AttendanceService() if session_id else None

    def draw_annotations(self, frame, tracks, detections, current_time):
        """Draws professional SaaS cyber-styled bounding boxes, IDs, and engagement badges."""
        h, w = frame.shape[:2]
        
        # Session header bar
        cv2.rectangle(frame, (0, 0), (w, 42), (15, 23, 42), -1)
        cv2.putText(
            frame,
            f"LIVE AI MONITOR | Active Faces: {len(tracks)} | Mode: Sustained Presence",
            (15, 26),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.62,
            (56, 189, 248),
            2,
            cv2.LINE_AA
        )

        for trk in tracks:
            bx, by, bw, bh = trk.box
            tid = trk.track_id
            
            # Find detection matching center
            det_match = next((d for d in detections if d["center"] == trk.centroid), None)
            pose = self.pose_estimator.estimate_pose(det_match) if det_match else {"yaw": 0, "pitch": 0, "orientation_label": "Forward (Attentive)"}
            
            # Box color: Emerald green for sustained present, bright Cyan for tracking
            color = (34, 197, 94) if trk.is_sustained_present else (56, 189, 248)
            cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), color, 2)
            
            # Corner accents
            line_len = int(min(bw, bh) * 0.25)
            cv2.line(frame, (bx, by), (bx + line_len, by), (255, 255, 255), 2)
            cv2.line(frame, (bx, by), (bx, by + line_len), (255, 255, 255), 2)
            
            # Label banner
            label = f"ID #{tid} | {trk.duration_seconds:.1f}s"
            if trk.is_sustained_present:
                label += " [PRESENT]"
            else:
                label += " [TRACKING...]"
                
            cv2.rectangle(frame, (bx, max(0, by - 22)), (bx + bw, by), color, -1)
            cv2.putText(
                frame,
                label,
                (bx + 4, max(12, by - 6)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (15, 23, 42) if trk.is_sustained_present else (255, 255, 255),
                1,
                cv2.LINE_AA
            )

            # Orientation label under box
            orient_text = f"Pose: {pose['orientation_label']}"
            cv2.putText(
                frame,
                orient_text,
                (bx, by + bh + 16),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.42,
                (226, 232, 240),
                1,
                cv2.LINE_AA
            )

        return frame

    def generate_simulated_frame(self, t):
        """Generates a high-framerate synthetic classroom stream with moving avatar participants."""
        w, h = 640, 480
        frame = np.full((h, w, 3), (20, 26, 38), dtype=np.uint8)

        # Draw grid backdrop
        for y in range(0, h, 40):
            cv2.line(frame, (0, y), (w, y), (30, 38, 52), 1)
        for x in range(0, w, 40):
            cv2.line(frame, (x, 0), (x, h), (30, 38, 52), 1)

        # 3 Simulated Desks / Students
        student_configs = [
            {"base_x": 120, "base_y": 180, "name": "Student A (Sustained)"},
            {"base_x": 320, "base_y": 200, "name": "Student B (Attentive)"},
            {"base_x": 500, "base_y": 190, "name": "Student C (Notes)"}
        ]

        detections = []
        for i, cfg in enumerate(student_configs):
            # Smooth sine motion
            offset_x = int(math.sin(t * 1.8 + i * 1.5) * 8)
            offset_y = int(math.cos(t * 1.4 + i) * 5)
            cx = cfg["base_x"] + offset_x
            cy = cfg["base_y"] + offset_y
            size = 80

            # Draw avatar head
            cv2.circle(frame, (cx, cy), size // 2, (60, 75, 100), -1)
            cv2.circle(frame, (cx, cy), size // 2, (90, 110, 140), 2)
            # Eyes
            cv2.circle(frame, (cx - 15, cy - 8), 4, (200, 220, 255), -1)
            cv2.circle(frame, (cx + 15, cy - 8), 4, (200, 220, 255), -1)

            bx = cx - size // 2
            by = cy - size // 2
            detections.append({
                "box": (bx, by, size, size),
                "confidence": 0.92,
                "center": (cx, cy),
                "landmarks": {"eyes": [(cx - 15, cy - 8), (cx + 15, cy - 8)]}
            })

        active_tracks = self.tracker.update(detections, current_time=t)
        annotated = self.draw_annotations(frame, active_tracks, detections, t)
        return annotated

def open_optimized_camera():
    """Attempts to open physical webcam with optimal hardware settings on Windows."""
    # Try DirectShow for low-latency Windows capture
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap = cv2.VideoCapture(0)

    if cap.isOpened():
        # Set MJPEG codec for hardware-accelerated 30+ FPS stream
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Drop lagged buffer frames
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
                    # Run face detection every 2nd frame for 30+ FPS smooth rendering
                    if frame_idx % 2 == 0:
                        cached_detections = processor.detector.detect_faces(frame)
                        cached_tracks = processor.tracker.update(cached_detections, current_time=loop_start)
                    
                    frame = processor.draw_annotations(frame, cached_tracks, cached_detections, loop_start)
            else:
                frame = processor.generate_simulated_frame(current_time)

            frame_idx += 1

            # High-efficiency JPEG encoding for smooth HTTP streaming
            _, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 72])
            frame_bytes = jpeg.tobytes()

            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

            # Dynamic sleep to maintain smooth consistent 30 FPS without stutter
            elapsed = time.time() - loop_start
            sleep_duration = max(0.001, frame_interval - elapsed)
            time.sleep(sleep_duration)
    finally:
        if has_real_cam and cap is not None:
            cap.release()

def create_demo_classroom_video(output_path, duration_seconds=8):
    """Generates an MP4 video file demonstrating simulated multi-student classroom at 30 FPS."""
    processor = VideoStreamProcessor()
    w, h = 640, 480
    fps = 30
    total_frames = int(duration_seconds * fps)

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(str(output_path), fourcc, fps, (w, h))

    for i in range(total_frames):
        t = float(i) / fps
        frame = processor.generate_simulated_frame(t)
        out.write(frame)

    out.release()
    return output_path
