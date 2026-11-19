import numpy as np

class VisualEngagementAnalyzer:
    """
    Computes visual behavioral engagement indicators based on head pose,
    movement dynamics, and gaze orientation proxies.
    
    Ethical Disclaimer:
    These metrics reflect observable physical activity and posture proxies.
    They do not purport to measure cognitive comprehension, intelligence, or emotional states.
    """
    def __init__(self):
        # Weights for visual score components
        self.w_orientation = 0.50  # Gaze/Head facing screen/board
        self.w_movement = 0.30     # Healthy natural micro-movement
        self.w_presence = 0.20     # Detection stability

    def evaluate_participant(self, pose_metrics, movement_metrics):
        """
        Evaluates a single participant's visual score (0 - 100).
        pose_metrics: dict with 'yaw', 'pitch', 'orientation_label'
        movement_metrics: (velocity, inactivity_duration_seconds)
        """
        yaw = abs(pose_metrics.get("yaw", 0.0))
        pitch = pose_metrics.get("pitch", 0.0)
        orientation = pose_metrics.get("orientation_label", "Forward (Attentive)")
        velocity, inactivity_sec = movement_metrics

        # 1. Orientation Score (0 - 100)
        if orientation == "Forward (Attentive)":
            orientation_score = 95.0 - (yaw * 0.5)
        elif orientation == "Downward (Desk/Notes)":
            # Looking down could be active note-taking
            orientation_score = 70.0
        else:
            # Sideways / Turned away
            orientation_score = max(20.0, 60.0 - (yaw * 0.8))

        # 2. Movement / Inactivity Score (0 - 100)
        # Moderate velocity (5-50 px/s) is natural; 0 for long time = asleep/inactive; > 120 px/s = frantic
        if inactivity_sec > 45.0:
            movement_score = max(15.0, 60.0 - (inactivity_sec * 0.5))
        elif 3.0 <= velocity <= 65.0:
            movement_score = 90.0
        elif velocity > 120.0:
            movement_score = 65.0  # high restlessness
        else:
            movement_score = 80.0

        # Weighted aggregate
        visual_score = (self.w_orientation * orientation_score) + (self.w_movement * movement_score) + (self.w_presence * 85.0)
        visual_score = float(np.clip(visual_score, 5.0, 98.0))

        return {
            "visual_score": round(visual_score, 1),
            "orientation_score": round(orientation_score, 1),
            "movement_score": round(movement_score, 1),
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
