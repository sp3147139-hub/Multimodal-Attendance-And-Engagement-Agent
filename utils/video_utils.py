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
        
        # Draw session header bar
        cv2.rectangle(frame, (0, 0), (w, 42), (15, 23, 42), -1)
        cv2.putText(
            frame,
            f"LIVE AI MONITOR | Active Faces: {len(tracks)} | Mode: Sustained Presence",
            (15, 26),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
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
            
            # Box color: Cyan for sustained present, Amber for newly detected / sustaining
            color = (34, 197, 94) if trk.is_sustained_present else (59, 130, 246)
            cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), color, 2)
            
            # Draw corner accents
            line_len = int(min(bw, bh) * 0.25)
            # Top-left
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
                (255, 255, 255),
                1,
                cv2.LINE_AA
            )

            # Draw orientation under box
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
        """Generates a synthetic high-tech classroom camera frame with moving student avatars."""
        w, h = 640, 480
        frame = np.full((h, w, 3), (24, 30, 42), dtype=np.uint8)

        # Draw grid backdrop
        for y in range(0, h, 40):
            cv2.line(frame, (0, y), (w, y), (35, 42, 58), 1)
        for x in range(0, w, 40):
            cv2.line(frame, (x, 0), (x, h), (35, 42, 58), 1)

        # Simulated students (3 desks)
        student_configs = [
            {"base_x": 120, "base_y": 180, "name": "Student A (Sustained)"},
            {"base_x": 320, "base_y": 200, "name": "Student B (Attentive)"},
            {"base_x": 500, "base_y": 190, "name": "Student C (Notes)"}
        ]

        detections = []
        for i, cfg in enumerate(student_configs):
            # Add micro movement
            offset_x = int(math.sin(t * 1.5 + i) * 6)
            offset_y = int(math.cos(t * 1.2 + i) * 4)
            cx = cfg["base_x"] + offset_x
            cy = cfg["base_y"] + offset_y
            size = 80

            # Draw avatar head
            cv2.circle(frame, (cx, cy), size // 2, (70, 85, 110), -1)
            cv2.circle(frame, (cx, cy), size // 2, (100, 120, 150), 2)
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

def generate_live_stream(session_id=None):
    """
    Yields multipart JPEG frames for the Flask video streaming route.
    Attempts physical camera first; gracefully switches to high-fidelity simulated camera feed.
    """
    processor = VideoStreamProcessor(session_id=session_id)
    cap = cv2.VideoCapture(0)
    has_real_cam = cap.isOpened()
    
    start_time = time.time()
    try:
        while True:
            current_time = time.time() - start_time
            if has_real_cam:
                ret, frame = cap.read()
                if not ret:
                    frame = processor.generate_simulated_frame(current_time)
                else:
                    detections = processor.detector.detect_faces(frame)
                    active_tracks = processor.tracker.update(detections, current_time=time.time())
                    frame = processor.draw_annotations(frame, active_tracks, detections, time.time())
            else:
                frame = processor.generate_simulated_frame(current_time)

            _, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
            frame_bytes = jpeg.tobytes()

            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            time.sleep(0.04)  # ~25 fps
    finally:
        if has_real_cam:
            cap.release()

def create_demo_classroom_video(output_path, duration_seconds=8):
    """Generates an MP4 video file demonstrating simulated multi-student classroom."""
    processor = VideoStreamProcessor()
    w, h = 640, 480
    fps = 20
    total_frames = int(duration_seconds * fps)

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(str(output_path), fourcc, fps, (w, h))

    for i in range(total_frames):
        t = float(i) / fps
        frame = processor.generate_simulated_frame(t)
        out.write(frame)

    out.release()
    return output_path
