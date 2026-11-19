import json
from ai_engine.gemini_service import GeminiService

class TeachingSuggestionEngine:
    """
    Pedagogical analytics engine.
    Uses Google Gemini API when configured; otherwise seamlessly falls back
    to an intelligent local rule-based pedagogical expert system.
    """
    def __init__(self):
        self.gemini = GeminiService()

    def generate_suggestions_for_session(self, session, engagement_logs=None, audio_logs=None):
        """
        Main entrypoint. Prepares anonymized data, tries Gemini, or falls back to rule-based.
        """
        # Prepare aggregated anonymized numerical summary
        summary = self._build_anonymized_summary(session, engagement_logs, audio_logs)

        # Attempt Gemini API first
        if self.gemini.is_available():
            try:
                suggestions = self.gemini.generate_suggestions(summary)
                suggestions["generated_by"] = f"gemini ({self.gemini.model})"
                return suggestions
            except Exception as e:
                print(f"[*] Gemini API call failed or unavailable ({e}); falling back to local rule-based AI engine.")

        # Fallback to Local Rule-based Expert System
        suggestions = self._generate_rule_based_suggestions(summary, engagement_logs, audio_logs)
        suggestions["generated_by"] = "local-rule-engine"
        return suggestions

    def _build_anonymized_summary(self, session, engagement_logs, audio_logs):
        """Constructs an ethical, privacy-preserving statistical dictionary."""
        enrolled = session.total_students_enrolled or 10
        present = session.total_present or 8
        rate = round((present / max(1, enrolled)) * 100, 1)

        v_scores = [log.visual_score for log in engagement_logs] if engagement_logs else [75.0]
        a_scores = [log.audio_score for log in engagement_logs] if engagement_logs else [70.0]
        c_scores = [log.combined_score for log in engagement_logs] if engagement_logs else [72.5]

        # Identify low engagement intervals
        low_intervals = []
        if engagement_logs:
            for log in engagement_logs:
                if log.combined_score < 65.0:
                    mins = int(log.timestamp_offset / 60)
                    low_intervals.append(f"{mins:02d}:00 - {mins+5:02d}:00")

        # Audio interaction summary
        levels = [log.interaction_level for log in audio_logs] if audio_logs else ["Teacher Monologue"]
        level_counts = {lvl: levels.count(lvl) for lvl in set(levels)}

        return {
            "title": session.title,
            "course_code": session.course_code,
            "enrolled": enrolled,
            "present": present,
            "attendance_rate": rate,
            "avg_engagement": round(sum(c_scores) / max(1, len(c_scores)), 1),
            "avg_visual": round(sum(v_scores) / max(1, len(v_scores)), 1),
            "avg_audio": round(sum(a_scores) / max(1, len(a_scores)), 1),
            "low_engagement_windows": ", ".join(low_intervals) if low_intervals else "None (stable engagement)",
            "audio_breakdown": str(level_counts)
        }

    def _generate_rule_based_suggestions(self, summary, engagement_logs, audio_logs):
        """
        Sophisticated rule-based pedagogical heuristics engine.
        Applies cognitive load theory, active learning benchmarks, and participation dynamics.
        """
        avg_score = summary["avg_engagement"]
        avg_visual = summary["avg_visual"]
        avg_audio = summary["avg_audio"]

        low_windows = []
        if engagement_logs:
            for log in engagement_logs:
                if log.combined_score < 65.0:
                    m = int(log.timestamp_offset / 60)
                    low_windows.append(f"{m:02d}:00 - {m+5:02d}:00")

        recommendations = []
        activities = []
        pacing = []

        # Heuristic 1: Mid-lecture attention drop (typical 20-30 min window)
        if low_windows:
            recommendations.append(
                f"Engagement dropped noticeably during {', '.join(low_windows[:2])}. Consider breaking continuous lecturing after 20 minutes with a quick interactive recall checkpoint."
            )
            activities.append("Think-Pair-Share: Give students 90 seconds to discuss the core concept with a neighbor.")

        # Heuristic 2: Low Audio Participation
        if avg_audio < 60.0:
            recommendations.append(
                "Audio participation indicators were low, suggesting predominantly passive listening. Introduce cold-calling on open questions or rapid live polling to encourage vocal interaction."
            )
            activities.append("Live MCQ Polling or Flash Quiz via smartphone/QR code.")
        elif avg_audio > 85.0:
            recommendations.append(
                "High acoustic energy indicates active peer discussion. Ensure the session transitions smoothly back from group buzz to structured synthesis."
            )

        # Heuristic 3: Visual Inattention or Inactivity
        if avg_visual < 65.0:
            recommendations.append(
                "Visual attention proxies detected prolonged downward gaze or sideways orientation. Use high-contrast visual diagrams, whiteboard sketches, or code demos to refocus attention."
            )
            activities.append("Live Code Refactoring / Diagram Annotation challenge.")

        # Default fallback recommendations if everything is smooth
        if not recommendations:
            recommendations.append("Overall engagement was excellent across all visual and audio metrics.")
            recommendations.append("Maintain the current balance of theoretical explanations and interactive examples.")
            recommendations.append("Offer optional advanced challenge questions for high-performing students.")

        overall_feedback = (
            f"The session recorded an overall multimodal engagement index of {avg_score}%. "
            f"Visual attention scored {avg_visual}% while acoustic interaction registered {avg_audio}%. "
            + ("Classroom focus was sustained throughout." if avg_score >= 75 else "Targeted active-learning interventions will help mitigate mid-session fatigue.")
        )

        pacing_advice = (
            "Recommended lecture structure: 15 minutes introductory concept -> 5 minutes peer discussion/poll -> "
            "20 minutes applied problem solving -> 5 minutes Q&A recap."
        )

        return {
            "overall_feedback": overall_feedback,
            "low_engagement_intervals": low_windows if low_windows else ["None detected"],
            "actionable_recommendations": recommendations,
            "suggested_activities": ", ".join(activities) if activities else "Peer Review, Live Polling, Interactive Coding",
            "pacing_advice": pacing_advice
        }
