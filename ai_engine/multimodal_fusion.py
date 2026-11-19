import numpy as np

class MultimodalFusionEngine:
    """
    Combines visual behavioral indicators and acoustic interaction dynamics
    into a calibrated multimodal engagement index.
    
    Robust against missing modalities (video-only or audio-only inputs).
    """
    def __init__(self, visual_weight=0.60, audio_weight=0.40):
        self.default_visual_weight = visual_weight
        self.default_audio_weight = audio_weight

    def fuse_frame(self, visual_metric=None, audio_metric=None):
        """
        Fuses a single timestamp slice.
        visual_metric: dict with 'visual_score'
        audio_metric: dict with 'audio_engagement_score'
        """
        has_visual = visual_metric is not None and "visual_score" in visual_metric and visual_metric["visual_score"] > 0
        has_audio = audio_metric is not None and "audio_engagement_score" in audio_metric

        if has_visual and has_audio:
            v_score = visual_metric["visual_score"]
            a_score = audio_metric["audio_engagement_score"]
            combined = (self.default_visual_weight * v_score) + (self.default_audio_weight * a_score)
        elif has_visual:
            v_score = visual_metric["visual_score"]
            a_score = 0.0
            combined = v_score  # Video-only mode
        elif has_audio:
            v_score = 0.0
            a_score = audio_metric["audio_engagement_score"]
            combined = a_score  # Audio-only mode
        else:
            v_score = 0.0
            a_score = 0.0
            combined = 0.0

        combined = float(np.clip(combined, 0.0, 100.0))

        if combined >= 75.0:
            category = "High Engagement"
        elif combined >= 50.0:
            category = "Moderate Engagement"
        else:
            category = "Low Observable Engagement"

        return {
            "visual_score": round(v_score, 1),
            "audio_score": round(a_score, 1),
            "combined_score": round(combined, 1),
            "category": category,
            "has_visual": has_visual,
            "has_audio": has_audio
        }

    def fuse_session_timeline(self, visual_timeline, audio_timeline):
        """
        Aligns visual and audio time series across the session length.
        visual_timeline: list of dicts with 'timestamp_offset' and 'visual_score'
        audio_timeline: list of dicts with 'timestamp_offset' and 'audio_engagement_score'
        """
        fused_timeline = []

        # Find maximum timestamp
        v_times = [item["timestamp_offset"] for item in visual_timeline] if visual_timeline else [0.0]
        a_times = [item["timestamp_offset"] for item in audio_timeline] if audio_timeline else [0.0]
        all_times = sorted(list(set(v_times + a_times)))

        v_dict = {item["timestamp_offset"]: item for item in visual_timeline} if visual_timeline else {}
        a_dict = {item["timestamp_offset"]: item for item in audio_timeline} if audio_timeline else {}

        for t in all_times:
            v_met = v_dict.get(t)
            a_met = a_dict.get(t)

            fused = self.fuse_frame(v_met, a_met)
            fused["timestamp_offset"] = t
            fused["faces_detected_count"] = v_met.get("participant_count", 0) if v_met else 0
            fused["inactivity_ratio"] = v_met.get("avg_inactivity", 0.0) if v_met else 0.0
            fused["interaction_level"] = a_met.get("interaction_level", "Unknown") if a_met else "Silent"
            fused_timeline.append(fused)

        return fused_timeline
