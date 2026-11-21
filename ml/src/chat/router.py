"""Intent Classification & Slot-Filling Router for CareMindAI.

Uses Google Gemini (gemini-3.5-flash-lite) with Structured JSON Output
to accurately triage student incoming messages into:
1. EMERGENCY: Acute safety crisis, suicidal ideation, self-harm.
2. FAQ: Institutional / campus factual queries (rooms, exam rules, medical center).
3. COUNSELING: Emotional distress, academic stress, lifestyle complaints.
4. GREETING: Casual greetings, pleasantries, brief acknowledgments.
"""

import json
import os
from typing import Any, Dict, List, Optional
import requests
from dotenv import load_dotenv

from ml.src.chat.constants import (
    ANALYSIS_JSON_SCHEMA,
    CRISIS_GUARDRAIL_KEYWORDS,
    FAQ_KEYWORDS,
    GREETING_KEYWORDS,
    ROUTER_SYSTEM_PROMPT,
)
from ml.src.chat.schemas import (
    ExtractedStudentSlots,
    IntentAnalysisOutput,
    IntentType,
)

load_dotenv()


class IntentRouter:
    """Triage gate for student incoming messages."""

    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-3.5-flash-lite"):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY", "")
        self.model = model
        self.endpoint_url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
            f"?key={self.api_key}"
        )

    def analyze(
        self,
        current_message: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> IntentAnalysisOutput:
        """Analyzes student message, classifying intent and extracting actionable slots."""
        # 1. Quick Emergency Keyword Guardrail (Zero-latency safety check for direct & implicit crisis)
        msg_lower = current_message.lower()
        for kw in CRISIS_GUARDRAIL_KEYWORDS:
            if kw in msg_lower:
                return IntentAnalysisOutput(
                    intent=IntentType.EMERGENCY,
                    is_emergency=True,
                    core_concern="Khủng hoảng tâm lý cấp tính, cần hỗ trợ khẩn cấp",
                    new_slots=ExtractedStudentSlots(suicidal_thoughts=1),
                )

        # 2. Call Gemini API with Structured Output Schema
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            return self._fallback_rule_based(current_message)

        prompt_payload = self._build_prompt_payload(current_message, conversation_history)

        try:
            resp = requests.post(
                self.endpoint_url,
                json=prompt_payload,
                headers={"Content-Type": "application/json"},
                timeout=15,
            )
            if resp.status_code == 200:
                resp_json = resp.json()
                candidates = resp_json.get("candidates", [])
                if not candidates or "content" not in candidates[0]:
                    return self._fallback_rule_based(current_message)

                parts = candidates[0]["content"].get("parts", [])
                if not parts or "text" not in parts[0]:
                    return self._fallback_rule_based(current_message)

                raw_text = parts[0]["text"].strip()
                if raw_text.startswith("```"):
                    lines = raw_text.splitlines()
                    if lines[0].startswith("```"):
                        lines = lines[1:]
                    if lines and lines[-1].startswith("```"):
                        lines = lines[:-1]
                    raw_text = "\n".join(lines).strip()

                data = json.loads(raw_text)

                # Defensive bidirectional safety sync
                intent_raw = str(data.get("intent", "COUNSELING")).upper().strip()
                raw_slots = data.get("new_slots", {}) or {}
                has_suicidal_slot = int(raw_slots.get("suicidal_thoughts") or 0) >= 1
                is_emerg = (
                    bool(data.get("is_emergency", False))
                    or (intent_raw == "EMERGENCY")
                    or has_suicidal_slot
                )

                if is_emerg:
                    final_intent = IntentType.EMERGENCY
                    raw_slots["suicidal_thoughts"] = 1
                else:
                    try:
                        final_intent = IntentType(intent_raw)
                    except ValueError:
                        final_intent = IntentType.COUNSELING

                return IntentAnalysisOutput(
                    intent=final_intent,
                    is_emergency=is_emerg,
                    core_concern=data.get("core_concern", current_message),
                    new_slots=ExtractedStudentSlots(**raw_slots),
                )
            else:
                return self._fallback_rule_based(current_message)

        except Exception:
            return self._fallback_rule_based(current_message)

    def _build_prompt_payload(
        self,
        current_message: str,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> Dict[str, Any]:
        """Prepares structured prompt contents for Gemini generateContent."""
        recent_history_text = ""
        if history:
            recent_turns = history[-4:]
            formatted = [
                f"- {item.get('role', 'user')}: {item.get('content', '')}"
                for item in recent_turns
            ]
            recent_history_text = "\nLịch sử trò chuyện gần nhất:\n" + "\n".join(formatted)

        user_content = (
            f"{recent_history_text}\n\n"
            f"Tin nhắn mới nhất của sinh viên:\n\"{current_message}\"\n\n"
            f"Hãy phân tích và trả về đúng JSON Schema:"
        )

        return {
            "system_instruction": {"parts": [{"text": ROUTER_SYSTEM_PROMPT}]},
            "contents": [{"parts": [{"text": user_content}]}],
            "generationConfig": {
                "response_mime_type": "application/json",
                "response_schema": ANALYSIS_JSON_SCHEMA,
                "temperature": 0.1,
            },
        }

    def _fallback_rule_based(self, message: str) -> IntentAnalysisOutput:
        """High-speed local regex/keyword fallback if API is unavailable."""
        msg_lower = message.lower()

        # Check FAQ patterns
        if any(kw in msg_lower for kw in FAQ_KEYWORDS):
            return IntentAnalysisOutput(
                intent=IntentType.FAQ,
                core_concern=message,
                is_emergency=False,
                new_slots=ExtractedStudentSlots(),
            )

        # Check Greeting
        if any(msg_lower.strip().startswith(g) for g in GREETING_KEYWORDS) and len(message.split()) <= 4:
            return IntentAnalysisOutput(
                intent=IntentType.GREETING,
                core_concern="Chào hỏi xã giao",
                is_emergency=False,
                new_slots=ExtractedStudentSlots(),
            )

        # Default to counseling
        return IntentAnalysisOutput(
            intent=IntentType.COUNSELING,
            core_concern=message,
            is_emergency=False,
            new_slots=ExtractedStudentSlots(),
        )
