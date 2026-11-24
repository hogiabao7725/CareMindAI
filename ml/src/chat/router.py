# //=============================================================================
# // CareMindAI - Intent Classification & Slot-Filling Router
# // File: ml/src/chat/router.py
# //=============================================================================

import json
import logging
import os
from typing import Any, Dict, List, Optional
from dotenv import load_dotenv

from ml.src.chat.constants import (
    ANALYSIS_JSON_SCHEMA,
    CRISIS_GUARDRAIL_KEYWORDS,
    FAQ_KEYWORDS,
    GREETING_KEYWORDS,
    ROUTER_SYSTEM_PROMPT,
)
from ml.src.chat.llm_client import LLMClient
from ml.src.chat.schemas import (
    ExtractedStudentSlots,
    IntentAnalysisOutput,
    IntentType,
)
from ml.src.chat.telemetry import observe

load_dotenv()
logger = logging.getLogger(__name__)


class IntentRouter:
    """Triage gate for student incoming messages using unified LLMClient."""

    def __init__(
        self,
        client: Optional[LLMClient] = None,
        provider: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ):
        self.client = client or LLMClient(provider=provider, api_key=api_key, model=model)

    # //=============================================================================
    # // Fast Safety Guardrail
    # //=============================================================================

    @observe(name="Crisis & Safety Check")
    def check_safety_guardrail(self, current_message: str) -> Optional[IntentAnalysisOutput]:
        """Zero-latency safety check for direct & implicit crisis keywords."""
        msg_lower = current_message.lower()
        for kw in CRISIS_GUARDRAIL_KEYWORDS:
            if kw in msg_lower:
                return IntentAnalysisOutput(
                    intent=IntentType.EMERGENCY,
                    is_emergency=True,
                    core_concern="Khủng hoảng tâm lý cấp tính, cần hỗ trợ khẩn cấp",
                    new_slots=ExtractedStudentSlots(suicidal_thoughts=1),
                )
        return None

    # //=============================================================================
    # // Intent & Factor Extraction via LLM
    # //=============================================================================

    @observe(name="Intent & Factor Extraction")
    def extract_intent_and_factors(
        self,
        current_message: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> IntentAnalysisOutput:
        """Calls configured LLM to triage intent and lifestyle factors."""
        messages = self._build_prompt_messages(current_message, conversation_history)

        try:
            data = self.client.generate_json(
                messages,
                temperature=0.1,
                max_tokens=800,
                schema=ANALYSIS_JSON_SCHEMA,
            )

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

        except Exception as e:
            logger.warning(f"[Router LLM Extraction Failed, using fallback] {e}")
            return self._fallback_rule_based(current_message)

    # //=============================================================================
    # // Orchestrated Analyze Method
    # //=============================================================================

    def analyze(
        self,
        current_message: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> IntentAnalysisOutput:
        """Full pipeline: Safety check first -> LLM extraction -> Fallback."""
        # 1. Zero-latency crisis check
        guardrail = self.check_safety_guardrail(current_message)
        if guardrail:
            return guardrail

        # 2. LLM semantic extraction
        return self.extract_intent_and_factors(current_message, conversation_history)

    # //=============================================================================
    # // Prompt Formatting & Rule-Based Fallback
    # //=============================================================================

    def _build_prompt_messages(
        self,
        current_message: str,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> List[Dict[str, str]]:
        """Prepares standard chat messages for Groq/Gemini."""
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

        return [
            {"role": "system", "content": ROUTER_SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]

    def _fallback_rule_based(self, message: str) -> IntentAnalysisOutput:
        """High-speed local regex/keyword fallback if LLM is unavailable."""
        guardrail = self.check_safety_guardrail(message)
        if guardrail:
            return guardrail

        msg_lower = message.lower()

        if any(kw in msg_lower for kw in FAQ_KEYWORDS):
            return IntentAnalysisOutput(
                intent=IntentType.FAQ,
                core_concern=message,
                is_emergency=False,
                new_slots=ExtractedStudentSlots(),
            )

        if any(g in msg_lower for g in GREETING_KEYWORDS):
            return IntentAnalysisOutput(
                intent=IntentType.GREETING,
                core_concern="Chào hỏi / Cảm ơn xã giao",
                is_emergency=False,
                new_slots=ExtractedStudentSlots(),
            )

        return IntentAnalysisOutput(
            intent=IntentType.COUNSELING,
            core_concern=message,
            is_emergency=False,
            new_slots=ExtractedStudentSlots(),
        )
