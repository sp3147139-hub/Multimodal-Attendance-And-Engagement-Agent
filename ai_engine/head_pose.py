import math
import numpy as np

class HeadPoseEstimator:
    """
    Estimates head pose (Yaw, Pitch, Roll) and visual behavioral indicators
    using face geometry and landmark displacement.
    Complies with decision-support guidelines (approximate behavioral proxies).
    """
    def __init__(self):
        # Rolling history per track_id: [prev_centroid, prev_yaw, prev_pitch, last_movement_time]
        self.track_history = {}

    def estimate_pose(self, face_detection):
        """
        Estimates yaw, pitch, roll from face box and detected landmarks.
        Returns:
            yaw: -90 (looking left) to +90 (looking right), 0 = straight
            pitch: -90 (looking down) to +90 (looking up), 0 = level
            roll: tilt angle in degrees
            orientation_label: 'Forward (Attentive)', 'Downward (Desk/Writing)', 'Sideways (Turned/Distracted)'
        """
        box = face_detection["box"]
        x, y, w, h = box
        cx, cy = face_detection["center"]
        landmarks = face_detection.get("landmarks", {})
        eyes = landmarks.get("eyes", [])

        yaw = 0.0
        pitch = 0.0
        roll = 0.0

        if len(eyes) == 2:
            left_eye, right_eye = eyes[0], eyes[1]
            # Roll is angle of line connecting eyes
            dx = right_eye[0] - left_eye[0]
            dy = right_eye[1] - left_eye[1]
            roll = math.degrees(math.atan2(dy, dx)) if dx != 0 else 0.0

            # Yaw approximation: eye midpoint offset from face horizontal center
            eyes_mid_x = (left_eye[0] + right_eye[0]) / 2.0
            x_offset = (eyes_mid_x - cx) / (w * 0.5)
            yaw = float(np.clip(x_offset * 45.0, -60.0, 60.0))

            # Pitch approximation: eye height relative to upper boundary
            eyes_mid_y = (left_eye[1] + right_eye[1]) / 2.0
            y_offset = (eyes_mid_y - (y + h * 0.35)) / (h * 0.35)
            pitch = float(np.clip(y_offset * -40.0, -50.0, 50.0))
        elif len(eyes) == 1:
            # Single eye visible suggests significant yaw turn
            eye_x = eyes[0][0]
            if eye_x < cx:
                yaw = -35.0  # Turn left
            else:
                yaw = 35.0   # Turn right
            pitch = 0.0
        else:
            # Fallback based on face box aspect ratio (w/h)
            aspect = w / float(h)
            if aspect < 0.72:
                pitch = -25.0  # Elongated perspective often downward tilt
            elif aspect > 0.95:
                yaw = 20.0     # Flattened projection often sideways angle

        # Determine approximate attention orientation category
        if abs(yaw) < 18.0 and abs(pitch) < 18.0:
            orientation_label = "Forward (Attentive)"
        elif pitch < -18.0:
            orientation_label = "Downward (Desk/Notes)"
        elif abs(yaw) >= 18.0:
            orientation_label = "Sideways (Turned/Distracted)"
        else:
            orientation_label = "Forward (Attentive)"

        return {
            "yaw": round(yaw, 1),
            "pitch": round(pitch, 1),
            "roll": round(roll, 1),
            "orientation_label": orientation_label
        }

    def compute_movement_metrics(self, track_id, current_center, current_time):
        """
        Computes velocity and inactivity index for a tracked participant.
        Returns: (movement_velocity, inactivity_duration_seconds)
        """
        if track_id not in self.track_history:
            self.track_history[track_id] = {
                "prev_center": current_center,
                "prev_time": current_time,
                "last_significant_move_time": current_time,
                "velocity": 0.0
            }
            return 0.0, 0.0

        hist = self.track_history[track_id]
        dt = max(0.001, current_time - hist["prev_time"])
        dx = current_center[0] - hist["prev_center"][0]
        dy = current_center[1] - hist["prev_center"][1]
        dist = math.hypot(dx, dy)
        velocity = dist / dt  # pixels per second

        # Detect movement threshold (e.g. 5 pixels movement)
        if dist > 5.0:
            hist["last_significant_move_time"] = current_time

        inactivity_sec = current_time - hist["last_significant_move_time"]

        # Update history
        hist["prev_center"] = current_center
        hist["prev_time"] = current_time
        hist["velocity"] = velocity

        return round(velocity, 2), round(inactivity_sec, 1)
