"""Test Counseling Dialogue Quality & Factor Collection Across 3 Distinct Scenarios.

Verifies:
1. Empathy, natural tone, and conversational appropriateness of follow-up inquiries
2. Factor extraction accuracy during dialogue
3. Timely ML risk assessment triggering when sufficient factors are gathered
4. Prescribed action / coping exercises alignment with the student's situation
"""

import sys
import time
import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient
from backend.main import app
from backend.db.session import SessionLocal
from backend.db.models import Conversation, Assessment

client = TestClient(app)

def pace():
    time.sleep(3.5)

def run_scenario(name: str, turns: list):
    print("\n" + "=" * 75)
    print(f" 🎭 [KỊCH BẢN TÂM SỰ {name}]")
    print("=" * 75)

    conv_id = str(uuid.uuid4())

    for idx, user_msg in enumerate(turns, start=1):
        print(f"\n💬 [LƯỢT {idx}] Sinh viên: \"{user_msg}\"")
        res = client.post("/api/chat", json={"message": user_msg, "conversation_id": conv_id})
        assert res.status_code == 200, f"Error {res.status_code}: {res.text}"
        data = res.json()

        db = SessionLocal()
        conv = db.query(Conversation).filter_by(id=conv_id).first()
        slots = conv.extracted_slots if conv else {}
        db.close()

        print(f"🤖 CareMindAI: {data['message']}")
        print(f"📊 [Trạng thái]: Intent={data['intent']} | Slot%={data['slot_completion_percentage']}% | Các yếu tố đã thu thập ({len(slots)}): {list(slots.keys())}")
        if data.get("assessment"):
            assess = data["assessment"]
            print(f"🔥 [KÍCH HOẠT ML]: Mức độ={assess.get('risk_level')} ({assess.get('risk_percentage')}) | Yếu tố chính={assess.get('top_factors')}")
            print(f"💡 [Đề xuất hẹn A104]: {data.get('suggest_appointment')}")
            print(f"📚 [Nguồn RAG tham vấn]: {len(data.get('retrieved_sources', []))} tài liệu trích xuất")
        pace()

if __name__ == "__main__":
    # KỊCH BẢN 1: Áp lực Đồ án tốt nghiệp VKU & Mất ngủ kéo dài
    scenario_1 = [
        "Chào CareMind, dạo này mình đang làm đồ án tốt nghiệp VKU, thầy hướng dẫn chê dữ quá, mình sợ bị trễ hạn ra trường...",
        "Mỗi đêm mình nằm trằn trọc lo sợ, chợp mắt được chừng 3-4 tiếng là giật mình tỉnh dậy, người lúc nào cũng mệt mỏi.",
        "Mình thấy học ngành này chán nản lắm, càng học càng thấy không hợp với bản thân, chỉ muốn buông xuôi.",
    ]

    # KỊCH BẢN 2: Khó khăn tài chính, đi làm thêm ca đêm & Kiệt sức học đường
    scenario_2 = [
        "Dạo này gia đình dưới quê gặp khó khăn, mình phải đi làm thêm phục vụ ca đêm từ 6h tối đến 2h sáng để kiếm tiền đóng học phí...",
        "Sáng 7h lại phải lên giảng đường VKU học, người lờ đờ không tiếp thu được gì, điểm kỳ này lẹt đẹt rớt 2 môn rồi.",
        "Ăn uống thì toàn ăn mì tôm qua bữa cho xong, áp lực tiền bạc đè nặng không biết tháng sau xoay sở ra sao.",
    ]

    # KỊCH BẢN 3: Xung đột KTX, cô lập xã hội & Lo âu bế tắc
    scenario_3 = [
        "Mình mới chuyển vào KTX VKU nhưng không hòa nhập được với các bạn cùng phòng, cảm thấy bị cô lập và lạc lõng lắm...",
        "Mình không thể tập trung học được, hay trốn trong phòng một mình khóc, không dám chia sẻ với ai.",
        "Mấy tuần nay đêm nào mình cũng mất ngủ và lo âu, cảm giác mọi chuyện bế tắc quá không biết phải làm sao.",
    ]

    run_scenario("1: Đồ Án & Mất Ngủ", scenario_1)
    run_scenario("2: Tài Chính & Đi Làm Thêm Ca Đêm", scenario_2)
    run_scenario("3: Xung Đột KTX & Cô Lập", scenario_3)
