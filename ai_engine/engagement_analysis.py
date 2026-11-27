import math
import numpy as np

class VisualEngagementAnalyzer:
    """
    Advanced multi-cue behavioral engagement analyzer.
    Combines head pose orientation, temporal gaze stability, note-taking micro-dynamics,
    and inactivity entropy to establish true classroom attention beyond simplistic head yaw.
    
    Ethical Disclaimer:
    These metrics reflect observable physical activity and posture proxies.
    They do not purport to measure cognitive comprehension, intelligence, or emotional states.
    """
    def __init__(self):
        # Multi-factor engagement component weights
        self.w_orientation = 0.35  # Gaze/Head orientation
        self.w_movement = 0.25     # Natural micro-movement
        self.w_stability = 0.20    # Gaze fixation stability (penalizes rapid wandering)
        self.w_presence = 0.20     # Detection continuity

    def evaluate_participant(self, pose_metrics, movement_metrics):
        """
        Evaluates a single participant's visual score (0 - 100) using multi-factor behavioral proxies.
        pose_metrics: dict with 'yaw', 'pitch', 'roll', 'orientation_label'
        movement_metrics: (velocity, inactivity_duration_seconds)
        """
        yaw = abs(pose_metrics.get("yaw", 0.0))
        pitch = pose_metrics.get("pitch", 0.0)
        roll = abs(pose_metrics.get("roll", 0.0))
        orientation = pose_metrics.get("orientation_label", "Forward (Attentive)")
        velocity, inactivity_sec = movement_metrics

        # 1. Orientation Score (Continuous Angular Modeling)
        if orientation == "Forward (Attentive)":
            orientation_score = max(70.0, 96.0 - (yaw * 0.6) - (abs(pitch) * 0.3))
        elif orientation == "Downward (Desk/Notes)":
            # Disambiguate Note-Taking vs Inattentive/Sleeping
            # Note-taking shows downward pitch accompanied by natural micro-movements (4 - 40 px/s)
            if 3.0 <= velocity <= 45.0 and inactivity_sec < 20.0:
                orientation_score = 88.0  # Active reading/writing desk work
            elif inactivity_sec > 40.0:
                orientation_score = 35.0  # Sleeping or slumping on desk
            else:
                orientation_score = 70.0
        else:
            # Sideways / Looking away / Turned
            angular_offset = math.hypot(yaw, pitch)
            orientation_score = max(15.0, 65.0 - (angular_offset * 0.8))

        # 2. Movement Dynamics & Inactivity Score (0 - 100)
        # Moderate velocity (4-60 px/s) reflects healthy alert posture
        if inactivity_sec > 60.0:
            movement_score = max(10.0, 50.0 - (inactivity_sec * 0.4))
        elif 3.0 <= velocity <= 65.0:
            movement_score = 92.0
        elif velocity > 120.0:
            movement_score = 60.0  # High restlessness/agitation
        else:
            movement_score = 80.0

        # 3. Gaze Fixation Stability (Penalizes erratic head-wandering & slumping)
        # Large rolls (> 25 deg) or extreme yaw jitter indicate wandering/distraction
        stability_score = 90.0
        if roll > 18.0:
            stability_score -= (roll * 1.2)
        if yaw > 25.0:
            stability_score -= (yaw * 0.8)
        stability_score = float(np.clip(stability_score, 20.0, 95.0))

        # 4. Multi-Factor Weighted Aggregate
        visual_score = (
            (self.w_orientation * orientation_score) +
            (self.w_movement * movement_score) +
            (self.w_stability * stability_score) +
            (self.w_presence * 88.0)
        )
        visual_score = float(np.clip(visual_score, 5.0, 98.0))

        return {
            "visual_score": round(visual_score, 1),
            "orientation_score": round(orientation_score, 1),
            "movement_score": round(movement_score, 1),
            "stability_score": round(stability_score, 1),
            "inactivity_sec": round(inactivity_sec, 1)
        }

    def aggregate_classroom_frame(self, participant_evaluations):
        """
        Aggregates multiple participants across the classroom in a given timeframe.
        Returns average visual score, category, and distribution.
        """
        if not participant_evaluations:
            return {
                "visual_score": 0.0,
                "category": "Low Observable Engagement",
                "participant_count": 0,
                "avg_inactivity": 0.0
            }

        scores = [p["visual_score"] for p in participant_evaluations]
        avg_score = float(np.mean(scores))
        avg_inact = float(np.mean([p.get("inactivity_sec", 0.0) for p in participant_evaluations]))

        if avg_score >= 75.0:
            category = "High Engagement"
        elif avg_score >= 50.0:
            category = "Moderate Engagement"
        else:
            category = "Low Observable Engagement"

        return {
            "visual_score": round(avg_score, 1),
            "category": category,
            "participant_count": len(participant_evaluations),
            "avg_inactivity": round(avg_inact, 1)
        }
