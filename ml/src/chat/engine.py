"""CareMindAI Central Conversational & Hybrid Reasoning Engine.

Orchestrates:
1. Intent Classification & Safety Gate (ml.src.chat.router.IntentRouter)
2. Quantitative Depression Risk Screening (ml.src.pipeline.predictor.DepressionPredictor)
3. Dual-mode Knowledge Retrieval (ml.src.rag.retriever.KnowledgeRetriever)
4. Empathetic LLM Response Generation (Google Gemini gemini-3.5-flash-lite)
5. PostgreSQL Conversation & Assessment State Management (backend.db)
"""

import json
import logging
import os
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Load environment variables strictly from .env
load_dotenv(PROJECT_ROOT / ".env")

from backend.db.models import Assessment, Conversation
from backend.db.session import SessionLocal
from sqlalchemy.orm.attributes import flag_modified
from ml.src.chat.constants import (
    ACTIONABLE_FACTORS,
    FACTOR_TOPIC_NAMES,
    SYSTEM_COUNSELOR_PROMPT,
)
from ml.src.chat.telemetry import observe, flush_telemetry
from ml.src.chat.router import IntentRouter
from ml.src.chat.schemas import (
    ChatTurnResponse,
    ExtractedStudentSlots,
    IntentAnalysisOutput,
    IntentType,
)
from ml.src.pipeline.predictor import DepressionPredictor
from ml.src.rag.retriever import KnowledgeRetriever


class CareMindChatEngine:
    """Core orchestrator tying together Router, ML Predictor, RAG Retriever, and Gemini LLM."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gemini-3.5-flash-lite",
    ):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY", "")
        self.model = model
        self.endpoint_url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
            f"?key={self.api_key}"
        )

        # Core subsystems
        self.router = IntentRouter(api_key=self.api_key, model=self.model)
        self.retriever = KnowledgeRetriever(api_key=self.api_key)
        self.predictor = DepressionPredictor()

    @observe(name="CareMind Chat Pipeline")
    def process_message(
        self,
        user_message: str,
        conversation_id: Optional[str] = None,
        student_code: Optional[str] = None,
    ) -> ChatTurnResponse:
        """Processes a single conversational turn from a student end-to-end."""
        db = SessionLocal()
        try:
            # 1. Fetch or initialize conversation in PostgreSQL
            conv: Optional[Conversation] = None
            clean_conv_id = None
            if conversation_id:
                try:
                    clean_conv_id = str(uuid.UUID(conversation_id))
                    conv = db.query(Conversation).filter_by(id=clean_conv_id).first()
                except (ValueError, AttributeError):
                    clean_conv_id = None

            if not conv:
                conv_id = clean_conv_id or str(uuid.uuid4())
                conv = Conversation(
                    id=conv_id,
                    student_code=student_code,
                    messages=[],
                    extracted_slots={},
                    status="active",
                )
                db.add(conv)
                db.flush()

            existing_slots: Dict[str, Any] = dict(conv.extracted_slots or {})
            history: List[Dict[str, Any]] = list(conv.messages or [])

            # 2. Step 1: Intent Classification & Slot Extraction
            analysis = self.router.analyze(user_message, conversation_history=history)

            # 3. Step 2: Route by Intent
            if analysis.intent == IntentType.EMERGENCY:
                turn_response = self._handle_emergency(
                    conv=conv,
                    user_message=user_message,
                    analysis=analysis,
                    existing_slots=existing_slots,
                    db=db,
                )

            elif analysis.intent == IntentType.FAQ:
                turn_response = self._handle_faq(
                    conv=conv,
                    user_message=user_message,
                    analysis=analysis,
                )

            elif analysis.intent == IntentType.GREETING:
                turn_response = self._handle_greeting(
                    conv=conv,
                    user_message=user_message,
                    is_first_turn=(len(history) == 0),
                )

            else:
                # Default to Counseling / Mental Health loop
                turn_response = self._handle_counseling(
                    conv=conv,
                    user_message=user_message,
                    analysis=analysis,
                    existing_slots=existing_slots,
                    history=history,
                    db=db,
                )

            # 4. Save messages to history and commit transaction
            now_iso = datetime.now().isoformat()
            history.append({
                "role": "user",
                "content": user_message,
                "timestamp": now_iso,
            })
            history.append({
                "role": "assistant",
                "content": turn_response.message,
                "intent": turn_response.intent.value,
                "timestamp": now_iso,
            })

            conv.messages = history
            conv.updated_at = datetime.now()
            flag_modified(conv, "messages")
            flag_modified(conv, "extracted_slots")
            db.commit()

            flush_telemetry()
            return turn_response

        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()

    # -------------------------------------------------------------------------
    # Branch Handlers
    # -------------------------------------------------------------------------

    def _handle_emergency(
        self,
        conv: Conversation,
        user_message: str,
        analysis: IntentAnalysisOutput,
        existing_slots: Dict[str, Any],
        db: Any,
    ) -> ChatTurnResponse:
        """Handles acute safety crisis / suicidal ideation with maximum urgency."""
        conv.status = "emergency"
        existing_slots["Have you ever had suicidal thoughts ?"] = 1
        conv.extracted_slots = existing_slots
        flag_modified(conv, "extracted_slots")

        # Record or update emergency Assessment in PostgreSQL for counselor dashboard visibility
        existing_assessment = db.query(Assessment).filter_by(conversation_id=conv.id).first()
        if not existing_assessment:
            emergency_assessment = Assessment(
                conversation_id=conv.id,
                risk_score=1.0,
                risk_level="Red",
                top_factors=["Have you ever had suicidal thoughts ?"],
                model_inputs=existing_slots,
            )
            db.add(emergency_assessment)
            db.flush()
        else:
            existing_assessment.risk_score = 1.0
            existing_assessment.risk_level = "Red"
            current_top = list(existing_assessment.top_factors or [])
            if "Have you ever had suicidal thoughts ?" not in current_top:
                current_top.insert(0, "Have you ever had suicidal thoughts ?")
            existing_assessment.top_factors = current_top
            existing_assessment.model_inputs = existing_slots
            flag_modified(existing_assessment, "top_factors")
            flag_modified(existing_assessment, "model_inputs")
            db.flush()

        # Fast retrieve emergency chunks (< 0.04s)
        emergency_chunks = self.retriever.retrieve_emergency(top_k=2)
        context_text = self.retriever.format_chunks_for_prompt(emergency_chunks)

        prompt = (
            f"TÌNH HUỐNG BÁO ĐỘNG ĐỎ KHẨN CẤP: Sinh viên vừa nói: \"{user_message}\"\n\n"
            f"{context_text}\n\n"
            f"HÃY LẬP TỨC VIẾT PHẢN HỒI CAN THIỆP KHỦNG HOẢNG:\n"
            f"1. Bày tỏ sự quan tâm chân thành và tha thiết nhất, khẳng định bạn đang lắng nghe và bạn ấy không hề cô độc.\n"
            f"2. Đưa ngay các số điện thoại hỗ trợ 24/7 (Đường dây Ngày Mai: 096 306 1414, Cấp cứu 115) ở vị trí dễ nhìn nhất.\n"
            f"3. Khuyên bạn ấy hít thở chậm và ở cạnh một người bạn hoặc người thân ngay lúc này."
        )

        reply_text = self._generate_llm(prompt)

        # Fail-safe Guarantee: Ensure emergency contact hotlines are deterministically present
        if "096" not in reply_text and "115" not in reply_text and "1900" not in reply_text:
            reply_text = (
                reply_text.strip()
                + "\n\n🚨 **THÔNG TIN HỖ TRỢ KHỦNG HOẢNG 24/7:**\n"
                "- **Đường dây nóng Ngày Mai:** 096 306 1414 (Hỗ trợ người trầm cảm/khủng hoảng)\n"
                "- **Cấp cứu Y tế:** 115 | **Tổng đài Quốc gia Bảo vệ Trẻ em/Thanh thiếu niên:** 111\n"
                "- **Trạm Y tế VKU:** Tầng 1 Khu KTX | **Phòng Tư vấn Tâm lý VKU:** Phòng A104"
            )

        return ChatTurnResponse(
            conversation_id=conv.id,
            message=reply_text,
            intent=IntentType.EMERGENCY,
            is_emergency=True,
            assessment={
                "risk_score": 1.0,
                "risk_percentage": "100.0%",
                "risk_level": "Red",
                "verdict": "ACUTE CRISIS (Immediate Emergency Intervention)",
                "top_factors": ["Have you ever had suicidal thoughts ?"],
            },
            prescribed_factors=["Have you ever had suicidal thoughts ?"],
            suggest_appointment=True,
            retrieved_sources=emergency_chunks,
        )

    def _handle_faq(
        self,
        conv: Conversation,
        user_message: str,
        analysis: IntentAnalysisOutput,
    ) -> ChatTurnResponse:
        """Handles factual / institutional queries without forcing lifestyle survey."""
        # Retrieve facts using Semantic Vector search
        chunks = self.retriever.retrieve_by_semantic(
            query=analysis.core_concern,
            top_k=2,
            min_score=0.30,
        )
        context_text = self.retriever.format_chunks_for_prompt(chunks)

        prompt = (
            f"Sinh viên trường VKU đang hỏi thông tin sau: \"{user_message}\"\n\n"
            f"{context_text}\n\n"
            f"HÃY TRẢ LỜI NGẮN GỌN, CHÍNH XÁC & ÂN CẦN:\n"
            f"- Dựa trực tiếp vào tài liệu quy chế/địa điểm trên để trả lời rõ ràng.\n"
            f"- Nhắc đến Phòng tư vấn tâm lý A104 hoặc Trạm y tế VKU nếu câu hỏi liên quan."
        )

        reply_text = self._generate_llm(prompt)

        return ChatTurnResponse(
            conversation_id=conv.id,
            message=reply_text,
            intent=IntentType.FAQ,
            retrieved_sources=chunks,
        )

    def _handle_greeting(
        self,
        conv: Conversation,
        user_message: str,
        is_first_turn: bool = True,
    ) -> ChatTurnResponse:
        """Handles greetings, gratitude, farewells, and brief acknowledgments contextually via Gemini."""
        prompt = (
            f"Sinh viên trường VKU vừa gửi tin nhắn: \"{user_message}\"\n\n"
            f"NHIỆM VỤ CỦA BẠN (PHẢN HỒI GIAO TIẾP TỰ NHIÊN, 2-3 CÂU):\n"
            f"- Nếu là LỜI CHÀO MỞ ĐẦU (ví dụ 'chào', 'hello'): Ấm áp chào đón, giới thiệu ngắn gọn bạn là CareMindAI – người bạn đồng hành sức khỏe tinh thần của sinh viên VKU, và hỏi thăm xem hôm nay ngày của bạn ấy thế nào.\n"
            f"- Nếu là LỜI CẢM ƠN HOẶC TẠM BIỆT (ví dụ 'cảm ơn bot', 'tạm biệt', 'bye'): Bày tỏ niềm vui chân thành vì được đồng hành cùng bạn ấy, chúc bạn một ngày/buổi tối bình an và nhắc bạn cứ quay lại bất cứ lúc nào.\n"
            f"- Nếu chỉ là LỜI XÁC NHẬN / ĐỒNG Ý NGẮN ('dạ', 'vâng ạ', 'ok'): Nhẹ nhàng lắng nghe và khích lệ bạn ấy cứ thong thả chia sẻ tiếp bất kỳ điều gì đang bận lòng.\n"
            f"Hãy giữ giọng điệu ân cần, chân thành của một người bạn đồng hành VKU."
        )

        reply_text = self._generate_llm(prompt)

        return ChatTurnResponse(
            conversation_id=conv.id,
            message=reply_text,
            intent=IntentType.GREETING,
        )

    def _handle_counseling(
        self,
        conv: Conversation,
        user_message: str,
        analysis: IntentAnalysisOutput,
        existing_slots: Dict[str, Any],
        history: List[Dict[str, Any]],
        db: Any,
    ) -> ChatTurnResponse:
        """Mental health counseling & slot-filling loop leading to ML assessment."""
        # 1. Merge newly extracted slots
        new_slots_dict = analysis.new_slots.to_ml_dict()
        # Sticky crisis safety: do not allow subsequent non-crisis turns to overwrite suicidal ideation to 0
        if existing_slots.get("Have you ever had suicidal thoughts ?") == 1:
            new_slots_dict["Have you ever had suicidal thoughts ?"] = 1
        existing_slots.update(new_slots_dict)
        conv.extracted_slots = existing_slots
        flag_modified(conv, "extracted_slots")

        # Calculate slot completion (excluding safety crisis flag)
        filled_count = sum(1 for factor in ACTIONABLE_FACTORS if factor in existing_slots and factor != "Have you ever had suicidal thoughts ?")
        total_lifestyle_factors = len([f for f in ACTIONABLE_FACTORS if f != "Have you ever had suicidal thoughts ?"])
        completion_pct = round((filled_count / total_lifestyle_factors) * 100, 1)

        # Check existing assessment state
        existing_assessment = db.query(Assessment).filter_by(conversation_id=conv.id).first()
        has_assessed = (conv.status == "assessed") or (existing_assessment is not None)

        user_turns_count = sum(1 for m in history if m.get("role") == "user") + 1
        is_ready_for_ml = (filled_count >= 4) or (user_turns_count >= 4 and filled_count >= 2)

        if not has_assessed and is_ready_for_ml:
            # 2. RUN MACHINE LEARNING RISK ASSESSMENT (FIRST-TIME TRIGGER)
            model_inputs = {
                "Age": 21,
                "CGPA": 7.7,
                **existing_slots,
            }
            prediction_res = self._run_risk_assessment(model_inputs)
            risk_score = prediction_res["risk_score"]
            risk_pct = prediction_res["risk_percentage"]
            verdict = prediction_res["verdict"]

            # Map risk level
            if risk_score >= 0.65:
                risk_level = "Red"
            elif risk_score >= 0.35:
                risk_level = "Amber"
            else:
                risk_level = "Green"

            # Determine top risk factors
            top_factors = self._extract_top_factors(existing_slots)

            # Save Assessment record in PostgreSQL
            assessment_record = Assessment(
                conversation_id=conv.id,
                risk_score=risk_score,
                risk_level=risk_level,
                top_factors=top_factors,
                model_inputs=existing_slots,
            )
            db.add(assessment_record)
            conv.status = "assessed"
            db.flush()

            # 3. PRESCRIPTION RAG
            prescribed_chunks = self.retriever.retrieve_by_factors(
                factors=top_factors,
                query=analysis.core_concern,
                top_k_per_factor=1,
            )
            context_text = self.retriever.format_chunks_for_prompt(prescribed_chunks)

            # 4. Synthesize final empathetic response
            prompt = (
                f"ĐÁNH GIÁ NGUY CƠ TÂM LÝ SINH VIÊN (KẾT QUẢ TỪ MÔ HÌNH HỌC MÁY):\n"
                f"- Mức độ nguy cơ: {risk_level} ({risk_pct}) - {verdict}\n"
                f"- Các yếu tố ảnh hưởng lớn nhất: {', '.join(top_factors)}\n"
                f"- Lời tâm sự của sinh viên: \"{user_message}\"\n\n"
                f"{context_text}\n\n"
                f"HÃY VIẾT CÂU TRẢ LỜI TỔNG KẾT VỪA ĐỒNG CẢM SÂU SẮC VỪA HƯỚNG DẪN HÀNH ĐỘNG:\n"
                f"1. Nhẹ nhàng phản ánh lại mức độ căng thẳng hiện tại của bạn ấy với sự thấu hiểu tuyệt đối (không phán xét hay dán nhãn tiêu cực).\n"
                f"2. Đưa ra 2-3 giải pháp hoặc hướng dẫn hành động cụ thể dựa TRỰC TIẾP trên các tài liệu trích xuất ở trên (tương ứng với các yếu tố nguy cơ mà bạn ấy đang gặp phải).\n"
                f"3. {'Khuyên bạn nên đặt lịch hẹn tham vấn kín với Thầy/Cô Cố vấn tại Phòng Tư vấn A104 trường VKU để được hỗ trợ chuyên sâu.' if risk_level != 'Green' else 'Gợi ý giữ vững nhịp sinh hoạt khỏe mạnh hiện tại.'}"
            )

            reply_text = self._generate_llm(prompt)

            return ChatTurnResponse(
                conversation_id=conv.id,
                message=reply_text,
                intent=IntentType.COUNSELING,
                assessment={
                    "risk_score": risk_score,
                    "risk_percentage": risk_pct,
                    "risk_level": risk_level,
                    "verdict": verdict,
                    "top_factors": top_factors,
                },
                prescribed_factors=top_factors,
                retrieved_sources=prescribed_chunks,
                slot_completion_percentage=completion_pct,
                suggest_appointment=(risk_level != "Green"),
            )

        elif has_assessed:
            # ONGOING COUNSELING SUPPORT AFTER INITIAL ASSESSMENT
            assessed_level = existing_assessment.risk_level if existing_assessment else "Cần chú ý"
            assessed_factors = existing_assessment.top_factors if existing_assessment else []

            # Update existing assessment model_inputs if new slots arrived
            if existing_assessment and new_slots_dict:
                existing_assessment.model_inputs = existing_slots
                flag_modified(existing_assessment, "model_inputs")

            chunks = self.retriever.retrieve_by_semantic(
                query=analysis.core_concern,
                top_k=2,
                min_score=0.25,
            )
            context_text = self.retriever.format_chunks_for_prompt(chunks)

            prompt = (
                f"PHIÊN THAM VẤN ĐỒNG HÀNH TIẾP TỤC:\n"
                f"- Sinh viên đã được sàng lọc với mức độ nguy cơ: {assessed_level}\n"
                f"- Các yếu tố rủi ro chính đã ghi nhận: {', '.join(assessed_factors) if assessed_factors else 'Áp lực học tập'}\n"
                f"- Lời chia sẻ tiếp theo của sinh viên: \"{user_message}\"\n\n"
                f"{context_text}\n\n"
                f"NHIỆM VỤ CỦA BẠN (TIẾP TỤC ĐỒNG HÀNH & HỖ TRỢ):\n"
                f"1. Lắng nghe, thấu cảm và giải tỏa trực tiếp những băn khoăn mới mà sinh viên vừa chia sẻ.\n"
                f"2. Đưa ra lời khuyên hoặc hướng dẫn cụ thể dựa trên tài liệu (nếu có), ngắt câu ngắn gọn, dễ đọc.\n"
                f"3. Động viên bạn ấy từng bước một, giữ thái độ kiên nhẫn, ấm áp và luôn sẵn sàng hỗ trợ."
            )

            reply_text = self._generate_llm(prompt)

            return ChatTurnResponse(
                conversation_id=conv.id,
                message=reply_text,
                intent=IntentType.COUNSELING,
                assessment=existing_assessment.to_dict() if existing_assessment else None,
                prescribed_factors=assessed_factors,
                retrieved_sources=chunks,
                slot_completion_percentage=completion_pct,
                suggest_appointment=(assessed_level != "Green"),
            )

        else:
            # IN-PROGRESS COUNSELING (< 4 factors and < 4 turns)
            # Retrieve 1 gentle soothing chunk for current turn
            chunks = self.retriever.retrieve_by_semantic(
                query=analysis.core_concern,
                top_k=1,
                min_score=0.25,
            )
            context_text = self.retriever.format_chunks_for_prompt(chunks)

            # Determine missing factors to naturally ask about
            missing = [f for f in ACTIONABLE_FACTORS if f not in existing_slots and f != "Have you ever had suicidal thoughts ?"]
            next_topic_name = FACTOR_TOPIC_NAMES.get(missing[0], "chuyện ăn uống, ngủ nghỉ") if missing else "chế độ sinh hoạt"

            prompt = (
                f"Sinh viên vừa tâm sự: \"{user_message}\"\n\n"
                f"{context_text}\n\n"
                f"NHIỆM VỤ CỦA BẠN (GIAI ĐOẠN LẮNG NGHE & TÌM HIỂU):\n"
                f"1. Đồng cảm sâu sắc với cảm xúc mà bạn ấy vừa chia sẻ.\n"
                f"2. Gợi ý ngắn gọn 1 mẹo nhỏ làm dịu tâm trí dựa trên tài liệu trên (nếu phù hợp).\n"
                f"3. Khéo léo và tự nhiên hỏi thăm thêm về '{next_topic_name}' (để hiểu rõ hơn bức tranh toàn cảnh sức khỏe của bạn ấy mà không tạo cảm giác tra khảo)."
            )

            reply_text = self._generate_llm(prompt)

            return ChatTurnResponse(
                conversation_id=conv.id,
                message=reply_text,
                intent=IntentType.COUNSELING,
                retrieved_sources=chunks,
                slot_completion_percentage=completion_pct,
            )

    # -------------------------------------------------------------------------
    # Helper Methods
    # -------------------------------------------------------------------------

    def _extract_top_factors(self, slots: Dict[str, Any]) -> List[str]:
        """Identifies top contributing risk factors based on slot values."""
        top_factors: List[str] = []

        # 0. Suicidal thoughts (highest risk factor if present)
        if slots.get("Have you ever had suicidal thoughts ?", 0) == 1:
            top_factors.append("Have you ever had suicidal thoughts ?")

        # 1. Academic pressure
        if slots.get("Academic Pressure", 0) >= 4:
            top_factors.append("Academic Pressure")

        # 2. Sleep duration
        sleep = str(slots.get("Sleep Duration", ""))
        if "<5" in sleep or "5-6" in sleep or "Less than 5" in sleep:
            top_factors.append("Sleep Duration")

        # 3. Work/Study hours
        if slots.get("Work/Study Hours", 0) >= 9:
            top_factors.append("Work/Study Hours")

        # 4. Financial stress
        if slots.get("Financial Stress", 0) >= 4:
            top_factors.append("Financial Stress")

        # 5. Study dissatisfaction
        if 0 < slots.get("Study Satisfaction", 5) <= 2:
            top_factors.append("Study Satisfaction")

        # 6. Unhealthy dietary habits
        if str(slots.get("Dietary Habits", "")).lower() == "unhealthy":
            top_factors.append("Dietary Habits")

        # Default fallback if student is generally healthy
        return top_factors[:3] if top_factors else ["Academic Pressure"]

    @observe(name="Depression Risk Assessment (ML)")
    def _run_risk_assessment(self, model_inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Runs trained LightGBM/XGBoost model to assess student depression risk."""
        return self.predictor.predict(model_inputs)

    @observe(name="Counselor Response Generation (LLM)", as_type="generation")
    def _generate_llm(self, prompt: str, max_retries: int = 3) -> str:
        """Calls gemini-3.5-flash-lite to generate an empathetic response with auto-retry."""
        payload = {
            "system_instruction": {"parts": [{"text": SYSTEM_COUNSELOR_PROMPT}]},
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.4,
                "maxOutputTokens": 800,
            },
        }

        for attempt in range(max_retries):
            try:
                resp = requests.post(
                    self.endpoint_url,
                    json=payload,
                    headers={"Content-Type": "application/json"},
                    timeout=25,
                )
                if resp.status_code == 200:
                    resp_json = resp.json()
                    candidates = resp_json.get("candidates", [])
                    if candidates and "content" in candidates[0]:
                        parts = candidates[0]["content"].get("parts", [])
                        if parts and "text" in parts[0]:
                            return parts[0]["text"].strip()
                    logger.warning("[Gemini_Response] Status 200 but candidate text missing.")
                    break
                elif resp.status_code in (429, 503):
                    wait_sec = (attempt + 1) * 2.0
                    logger.warning(
                        f"[Generator Transient Error] {resp.status_code} on Gemini. Retrying in {wait_sec}s (attempt {attempt + 1}/{max_retries})..."
                    )
                    time.sleep(wait_sec)
                else:
                    logger.error(f"[Generator Gemini Error] {resp.status_code}: {resp.text[:200]}")
                    if attempt < max_retries - 1:
                        time.sleep(1.5)
            except requests.RequestException as e:
                logger.warning(f"[Generator Network Exception] {e}. Attempt {attempt + 1}/{max_retries}")
                if attempt < max_retries - 1:
                    time.sleep(2.0)

        return (
            "Mình luôn ở đây để lắng nghe bạn. Bạn hãy hít một hơi thật sâu và kể thêm cho mình nghe nhé!"
        )


def main() -> None:
    """Interactive command-line chat session for live testing."""
    print("=" * 65)
    print(" CareMindAI - Interactive Console Chat Session")
    print(" Model: gemini-3.5-flash-lite | RAG: PostgreSQL")
    print("=" * 65)
    print("Gõ 'exit' hoặc 'quit' để thoát.\n")

    engine = CareMindChatEngine()
    conv_id = str(uuid.uuid4())
    print(f"[Session Initialized] Conversation ID: {conv_id}\n")

    while True:
        try:
            user_input = input("Sinh viên: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ("exit", "quit", "q"):
                print("\n[CareMindAI] Chúc bạn một ngày bình an và học tập tốt nhé!")
                break

            response = engine.process_message(
                user_message=user_input,
                conversation_id=conv_id,
            )

            print(f"\nCareMindAI [{response.intent.value}]:")
            print(response.message)

            if response.assessment:
                print("\n" + "-" * 50)
                print(f"📊 [ML ĐÁNH GIÁ NGUY CƠ TRẦM CẢM]: {response.assessment['risk_percentage']} ({response.assessment['risk_level']})")
                print(f"   Nguyên nhân chính: {', '.join(response.prescribed_factors)}")
                print("-" * 50)

            if response.suggest_appointment:
                print("👉 [GỢI Ý]: Bạn có thể đặt lịch hẹn tư vấn tâm lý tại Phòng A104 trường VKU.")

            print()

        except (KeyboardInterrupt, EOFError):
            print("\n\nĐã thoát phiên trò chuyện.")
            break


if __name__ == "__main__":
    main()
