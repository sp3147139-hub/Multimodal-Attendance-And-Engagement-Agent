import json
import requests
from config import Config

class GeminiService:
    """
    Communicates with Google Gemini API for pedagogic decision support.
    Privacy Guarantee: Transmits ONLY aggregated, anonymized statistical summaries.
    Strictly NO raw video frames, faces, or student identities are ever transmitted.
    """
    def __init__(self, api_key=None, model=None):
        self.api_key = api_key or Config.GEMINI_API_KEY
        self.model = model or Config.GEMINI_MODEL or "gemini-2.0-flash"
        self.api_endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"

    def is_available(self):
        """Checks if an API key is configured."""
        return bool(self.api_key and len(self.api_key.strip()) > 10)

    def generate_suggestions(self, aggregated_summary):
        """
        Calls Gemini API with anonymized session metrics.
        Returns parsed suggestions dict or raises Exception for fallback.
        """
        if not self.is_available():
            raise ValueError("Gemini API key is not configured.")

        prompt = f"""
You are an expert pedagogical consultant and classroom instructional coach assisting a university/school teacher.
Analyze the following ANONYMIZED, AGGREGATED classroom attendance and multimodal engagement data:

Session Overview:
- Course: {aggregated_summary.get('course_code', 'N/A')} - {aggregated_summary.get('title', 'Lecture Session')}
- Total Enrolled: {aggregated_summary.get('enrolled', 0)}
- Total Present: {aggregated_summary.get('present', 0)} ({aggregated_summary.get('attendance_rate', 0)}%)
- Average Multimodal Engagement Score: {aggregated_summary.get('avg_engagement', 0)} / 100
- Visual Attention Score: {aggregated_summary.get('avg_visual', 0)} / 100
- Audio Participation Score: {aggregated_summary.get('avg_audio', 0)} / 100
- Low Engagement Time Windows: {aggregated_summary.get('low_engagement_windows', 'None detected')}
- Audio Interaction Breakdown: {aggregated_summary.get('audio_breakdown', 'N/A')}

Guidelines:
1. Act as a supportive decision-support coach, NOT a punitive monitoring system.
2. Focus on actionable teaching methods (interactive polling, group discussions, think-pair-share, break pacing).
3. Identify why engagement may have dipped and how to proactively engage the class next time.

Respond STRICTLY in valid JSON format with the following keys:
{{
    "overall_feedback": "A 2-3 sentence executive assessment of classroom dynamics.",
    "low_engagement_intervals": ["interval 1", "interval 2"],
    "actionable_recommendations": [
        "Recommendation 1",
        "Recommendation 2",
        "Recommendation 3"
    ],
    "suggested_activities": "2-3 specific interactive classroom activities to revitalize attention.",
    "pacing_advice": "Advice on pacing, lecture duration vs interactive segment distribution."
}}
"""

        headers = {"Content-Type": "application/json"}
        payload = {
            "contents": [{
                "parts": [{"text": prompt}]
            }],
            "generationConfig": {
                "temperature": 0.3,
                "maxOutputTokens": 1000
            }
        }

        url = f"{self.api_endpoint}?key={self.api_key}"
        response = requests.post(url, headers=headers, json=payload, timeout=12)

        if response.status_code != 200:
            raise RuntimeError(f"Gemini API returned status {response.status_code}: {response.text}")

        resp_json = response.json()
        raw_text = resp_json["candidates"][0]["content"]["parts"][0]["text"]
        
        # Clean potential markdown wrapping (e.g. ```json ... ```)
        cleaned_text = raw_text.strip()
        if cleaned_text.startswith("```"):
            lines = cleaned_text.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            cleaned_text = "\n".join(lines).strip()

        parsed = json.loads(cleaned_text)
        return parsed
