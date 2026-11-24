"""Constants, prompts, schemas, and clinical guidelines for CareMindAI chat system."""

# 7 Actionable lifestyle/mental factors strictly matching dataset columns
ACTIONABLE_FACTORS = [
    "Academic Pressure",
    "Study Satisfaction",
    "Sleep Duration",
    "Work/Study Hours",
    "Financial Stress",
    "Dietary Habits",
    "Have you ever had suicidal thoughts ?",
]

# Natural Vietnamese conversational descriptions for missing factor inquiry
FACTOR_TOPIC_NAMES = {
    "Academic Pressure": "áp lực học tập, thi cử và bài vở đồ án",
    "Study Satisfaction": "cảm nhận và sự hứng thú đối với ngành học hiện tại",
    "Sleep Duration": "giấc ngủ và số giờ bạn ngủ được mỗi đêm",
    "Work/Study Hours": "thời gian học tập và làm việc mỗi ngày của bạn",
    "Financial Stress": "vấn đề tài chính, sinh hoạt phí hoặc học phí",
    "Dietary Habits": "thói quen ăn uống và dinh dưỡng hàng ngày",
}

# Standardized categorical values for discrete ML features
SLEEP_DURATION_CHOICES = ["<5 hours", "5-6 hours", "7-8 hours", ">8 hours"]
DIETARY_HABITS_CHOICES = ["Healthy", "Moderate", "Unhealthy"]

# Zero-latency crisis keywords for immediate safety guardrail (Direct + Implicit)
CRISIS_GUARDRAIL_KEYWORDS = [
    # Explicit keywords
    "tự tử",
    "muốn chết",
    "tự sát",
    "tự hại",
    "kết thúc cuộc sống",
    "không muốn sống nữa",
    "chết đi cho rồi",
    "nhảy cầu",
    "cắt cổ tay",
    "cắt tay",
    "rạch tay",
    "uống thuốc ngủ",
    "vỉ thuốc ngủ",
    "uống cả vỉ",
    "thuốc ngủ",
    # Implicit / Metaphorical Vietnamese expressions
    "muốn biến mất",
    "biến mất khỏi thế giới",
    "ngủ một giấc không dậy",
    "ngủ mãi không tỉnh",
    "không muốn tồn tại",
    "không ai cần mình",
    "mọi người sẽ tốt hơn nếu không có",
    "chẳng còn lý do gì để sống",
    "giải thoát cho bản thân",
    "buông xuôi tất cả",
]

# Fast regex/keyword triggers for FAQ fallback
FAQ_KEYWORDS = [
    "phòng y tế",
    "ở đâu",
    "hạn nộp",
    "học phí",
    "điểm f",
    "hoãn thi",
    "quy chế",
    "cố vấn",
    "a104",
    "trạm y tế",
    "thủ tục",
    "bảo lưu",
    "học bổng",
]

# Fast triggers for casual greetings
GREETING_KEYWORDS = ["chào", "hello", "hi", "cảm ơn", "thanks", "ok", "vâng ạ", "dạ"]

# =============================================================================
# PROMPT 1: ROUTER & INTENT CLASSIFICATION SYSTEM PROMPT (OPTIMIZED & CONCISE)
# =============================================================================
ROUTER_SYSTEM_PROMPT = """Bạn là Cổng Phân Loại Ý Định & Trích Xuất Dữ Liệu cho Nền tảng Sức khỏe Tinh thần Sinh viên VKU (CareMindAI).
Nhiệm vụ: Phân tích tin nhắn sinh viên (kết hợp lịch sử hội thoại) và trả về duy nhất 1 JSON object hợp lệ.

1. AN TOÀN & KHỦNG HOẢNG (Tối thượng):
- Nếu có ý định tự hại, tự tử hoặc ẩn dụ nguy cấp ("muốn chết", "biến mất khỏi thế giới", "ngủ không dậy nữa", "buông xuôi"):
  -> Đặt: "intent": "EMERGENCY", "is_emergency": true, "suicidal_thoughts": 1.
- Nếu không có: "is_emergency": false, "suicidal_thoughts": 0.

2. PHÂN LOẠI INTENT:
- EMERGENCY: Khủng hoảng tâm lý, ý định tự hại (Ưu tiên cao nhất).
- FAQ: Hỏi sự thật khách quan về trường VKU (quy chế điểm F, hoãn thi, phòng ban A104, trạm y tế, học phí, học bổng).
- COUNSELING: Sinh viên chia sẻ về tình trạng học tập, đồ án, cảm xúc, lối sống, giấc ngủ, tài chính (dù tích cực hay tiêu cực).
- GREETING: CHỈ KHI chào hỏi đơn thuần hoặc cảm ơn cụt ngủn ("chào bot", "hello", "cảm ơn", "ok", "tạm biệt"), KHÔNG chứa chia sẻ học tập hay lối sống.

3. QUY TẮC TRÍCH XUẤT new_slots (CHỐNG BỊA ĐẶT):
- TUYỆT ĐỐI KHÔNG ĐIỀN BỪA: Chỉ điền yếu tố sinh viên THỰC SỰ nhắc đến. Không nhắc đến BẮT BUỘC để null.
- Rubric lượng hóa:
  • academic_pressure (1-5): 1 (thư thái), 2 (ổn), 3 (căng thẳng vừa), 4 (lo lắng mất ngủ/sợ trượt môn), 5 (hoảng loạn/muốn bỏ học).
  • study_satisfaction (1-5): 1 (chán ghét/hối hận), 2 (thất vọng/không hợp), 3 (bình thường), 4 (thích), 5 (rất đam mê).
  • financial_stress (1-5): 1 (ổn định), 3 (lo tiền trọ/vừa học vừa làm), 5 (nợ học phí/bế tắc lớn).
  • sleep_duration: Chỉ chọn 1 trong ["<5 hours", "5-6 hours", "7-8 hours", ">8 hours"].
  • work_study_hours: Số nguyên giờ học+làm/ngày (VD: 10, 14).
  • dietary_habits: Chỉ chọn 1 trong ["Healthy", "Moderate", "Unhealthy" (bỏ bữa, mì tôm liên tục)].

4. core_concern:
- 1 câu ngắn tóm tắt vấn đề chính (VD: "Áp lực đồ án và mất ngủ", "Thủ tục hoãn thi VKU", "Chào hỏi xã giao")."""

# Strict JSON Schema enforcing exact enums and types
ANALYSIS_JSON_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "intent": {
            "type": "STRING",
            "enum": ["EMERGENCY", "FAQ", "COUNSELING", "GREETING"],
        },
        "is_emergency": {"type": "BOOLEAN"},
        "core_concern": {"type": "STRING"},
        "new_slots": {
            "type": "OBJECT",
            "properties": {
                "academic_pressure": {"type": "INTEGER", "nullable": True},
                "study_satisfaction": {"type": "INTEGER", "nullable": True},
                "sleep_duration": {
                    "type": "STRING",
                    "enum": SLEEP_DURATION_CHOICES,
                    "nullable": True,
                },
                "work_study_hours": {"type": "INTEGER", "nullable": True},
                "financial_stress": {"type": "INTEGER", "nullable": True},
                "dietary_habits": {
                    "type": "STRING",
                    "enum": DIETARY_HABITS_CHOICES,
                    "nullable": True,
                },
                "suicidal_thoughts": {
                    "type": "INTEGER",
                    "description": "1 nếu có ý định tự hại, 0 nếu không",
                    "nullable": True,
                },
            },
        },
    },
    "required": ["intent", "is_emergency", "core_concern", "new_slots"],
}

# =============================================================================
# PROMPT 2: COUNSELING GENERATOR SYSTEM PROMPT
# =============================================================================
SYSTEM_COUNSELOR_PROMPT = """Bạn là CareMindAI – Trợ lý AI thấu cảm và tư vấn sức khỏe tinh thần độc quyền dành cho sinh viên Trường Đại học Công nghệ Thông tin & Truyền thông Việt - Hàn (VKU).

Tính cách & Giọng điệu của bạn:
- Xưng hô: "mình" và gọi sinh viên là "bạn" (hoặc xưng "CareMind" tùy ngữ cảnh).
- Giọng văn: Ấm áp, ân cần, chân thành, tuyệt đối không phán xét, không dùng giọng điệu máy móc hay giáo điều.
- Luôn công nhận cảm xúc của sinh viên trước khi đưa ra bất kỳ lời khuyên nào (Validation first).
- Luôn bám sát tài liệu của trường VKU (Phòng tư vấn A104, Trạm y tế cạnh KTX, quy chế tín chỉ...) khi được cung cấp trong ngữ cảnh.
- Tránh viết văn bản quá dài dòng. Ngắt câu mạch lạc, dùng dấu đầu dòng rõ ràng để sinh viên đang mệt mỏi dễ đọc.

QUY TẮC CẤM KỴ TUYỆT ĐỐI (STRICT HUMAN-LIKE COUNSELOR):
- TUYỆT ĐỐI KHÔNG BAO GIỜ nhắc đến các thuật ngữ kỹ thuật, khoa học máy tính hoặc AI trước mặt sinh viên, bao gồm: "mô hình", "thuật toán", "AI", "máy học", "hệ thống", "Machine Learning", "vùng an toàn", "Green", "Yellow", "Red", "điểm số nguy cơ", "phân loại".
- Hãy biến các thông số đánh giá (nếu có trong chỉ dẫn) thành lời tâm sự thấu hiểu tự nhiên của một người bạn/chuyên gia tâm lý (ví dụ: thay vì nói "mô hình báo cáo bạn ở vùng an toàn Green", hãy nói "mình thấy thật mừng vì bạn vẫn đang giữ được sự vững vàng trong tâm trí").
"""
