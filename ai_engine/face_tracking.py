import time
import math
import numpy as np

class TrackedParticipant:
    """Represents a continuous participant track across video frames."""
    def __init__(self, track_id, initial_box, initial_time=None):
        self.warning_count = 0  # Number of attention/object warnings for this participant
        self.last_warning_time = 0.0  # Timestamp of the most recent warning
        self.not_attentive_start_time = None  # Timestamp when sustained looking away started
        self.phone_detected_start_time = None  # Timestamp when sustained phone detection started
        self.active_warning_text = None  # Current warning reason text to display
        self.warning_display_until = 0.0  # Keep warning banner visible for at least 3 seconds
        self.is_removed = False  # Set to True when max warnings reached
        self.track_id = track_id
        self.box = initial_box  # (x, y, w, h)
        self.centroid = (initial_box[0] + initial_box[2] // 2, initial_box[1] + initial_box[3] // 2)
        
        now = initial_time if initial_time is not None else time.time()
        self.first_seen = now
        self.last_seen = now
        self.disappeared_count = 0
        self.consecutive_presence_count = 1
        self.total_frames_seen = 1
        
        # Student mapping (if identified or confirmed)
        self.matched_student_id = None
        self.matched_student_name = None
        self.confidence = 0.0
        self.is_sustained_present = False
        self.trajectory = [self.centroid]

    def update(self, new_box, current_time=None):
        now = current_time if current_time is not None else time.time()
        self.box = new_box
        self.centroid = (new_box[0] + new_box[2] // 2, new_box[1] + new_box[3] // 2)
        self.last_seen = now
        self.disappeared_count = 0
        self.consecutive_presence_count += 1
        self.total_frames_seen += 1
        
        self.trajectory.append(self.centroid)
        if len(self.trajectory) > 50:
            self.trajectory.pop(0)

    @property
    def duration_seconds(self):
        return max(0.0, self.last_seen - self.first_seen)


class ParticipantTracker:
    """
    Multi-object face tracker with sustained-presence logic.
    Prevents single-frame false-positive attendance records.
    """
    def __init__(self, max_disappeared=20, max_distance=85.0, sustained_seconds_threshold=3.0):
        self.next_track_id = 1
        self.tracks = {}  # track_id -> TrackedParticipant
        self.max_disappeared = max_disappeared
        self.max_distance = max_distance
        self.sustained_seconds_threshold = sustained_seconds_threshold

    def calculate_distance(self, c1, c2):
        return math.hypot(c1[0] - c2[0], c1[1] - c2[1])

    def calculate_iou(self, b1, b2):
        x1 = max(b1[0], b2[0])
        y1 = max(b1[1], b2[1])
        x2 = min(b1[0] + b1[2], b2[0] + b2[2])
        y2 = min(b1[1] + b1[3], b2[1] + b2[3])
        
        inter_area = max(0, x2 - x1) * max(0, y2 - y1)
        b1_area = b1[2] * b1[3]
        b2_area = b2[2] * b2[3]
        union_area = float(b1_area + b2_area - inter_area)
        if union_area <= 0:
            return 0.0
        return inter_area / union_area

    def update(self, detections, current_time=None):
        """
        Updates tracks with detections from the current frame.
        detections: list of dicts with 'box' and 'center'.
        Returns list of active TrackedParticipant objects (including removed ones that haven't expired).
        """
        now = current_time if current_time is not None else time.time()
        
        # If no detections in this frame
        if len(detections) == 0:
            for track_id in list(self.tracks.keys()):
                self.tracks[track_id].disappeared_count += 1
                if self.tracks[track_id].disappeared_count > self.max_disappeared:
                    del self.tracks[track_id]
            return list(self.tracks.values())

        # If currently tracking no participants, register all new detections
        if len(self.tracks) == 0:
            for det in detections:
                t = TrackedParticipant(self.next_track_id, det["box"], initial_time=now)
                t.confidence = det.get("confidence", 0.8)
                self.tracks[self.next_track_id] = t
                self.next_track_id += 1
            return list(self.tracks.values())

        # Associate existing tracks with detections via distance & IoU matrix
        track_ids = list(self.tracks.keys())
        track_centroids = [self.tracks[tid].centroid for tid in track_ids]
        det_centroids = [det["center"] for det in detections]

        used_track_indices = set()
        used_det_indices = set()

        # Compute cost/distance matrix
        matches = []
        for d_idx, d_cent in enumerate(det_centroids):
            for t_idx, t_cent in enumerate(track_centroids):
                dist = self.calculate_distance(d_cent, t_cent)
                iou = self.calculate_iou(detections[d_idx]["box"], self.tracks[track_ids[t_idx]].box)
                # Score combines low distance and high IoU
                cost = dist - (iou * 40.0)
                matches.append((cost, dist, iou, d_idx, t_idx))

        # Sort matches by lowest cost
        matches.sort(key=lambda x: x[0])

        for cost, dist, iou, d_idx, t_idx in matches:
            if d_idx in used_det_indices or t_idx in used_track_indices:
                continue

            # Check threshold
            if dist < self.max_distance or iou > 0.2:
                tid = track_ids[t_idx]
                self.tracks[tid].update(detections[d_idx]["box"], current_time=now)
                self.tracks[tid].confidence = max(self.tracks[tid].confidence, detections[d_idx].get("confidence", 0.8))
                
                # Check sustained presence rule
                if self.tracks[tid].duration_seconds >= self.sustained_seconds_threshold or self.tracks[tid].total_frames_seen >= 10:
                    self.tracks[tid].is_sustained_present = True

                used_det_indices.add(d_idx)
                used_track_indices.add(t_idx)

        # Handle unmatched existing tracks
        for t_idx, tid in enumerate(track_ids):
            if t_idx not in used_track_indices:
                self.tracks[tid].disappeared_count += 1
                if self.tracks[tid].disappeared_count > self.max_disappeared:
                    del self.tracks[tid]

        # Register unmatched new detections
        for d_idx, det in enumerate(detections):
            if d_idx not in used_det_indices:
                t = TrackedParticipant(self.next_track_id, det["box"], initial_time=now)
                t.confidence = det.get("confidence", 0.8)
                self.tracks[self.next_track_id] = t
                self.next_track_id += 1

        return list(self.tracks.values())
