"""Test subtle, empathetic probing of missing factors across progressive turns."""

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
from backend.db.models import Conversation

client = TestClient(app)

def test_subtle_probing():
    print("\n" + "=" * 75)
    print(" 🕵️ [KIỂM THỬ: HỎI THĂM TỰ NHIÊN & BỔ SUNG YẾU TỐ CÒN THIẾU]")
    print("=" * 75)

    conv_id = str(uuid.uuid4())

    # LƯỢT 1: Chỉ chia sẻ ĐÚNG 1 YẾU TỐ: Áp lực học tập
    msg1 = "Chào bạn, dạo này mình thấy việc học ở trường VKU áp lực quá, bài vở dồn dập nhiều lúc mình thấy quá tải."
    print(f"\n[LƯỢT 1] Sinh viên: \"{msg1}\"")
    r1 = client.post("/api/chat", json={"message": msg1, "conversation_id": conv_id})
    assert r1.status_code == 200
    d1 = r1.json()

    print(f"\n🤖 CareMindAI phản hồi:")
    print(f"\"{d1['message']}\"")
    print(f"\n📊 Trạng thái: Has Assessment = {d1.get('assessment') is not None} | Slot% = {d1.get('slot_completion_percentage')}%")

    time.sleep(3.5)

    # LƯỢT 2: Trả lời câu hỏi thăm của bot về Giấc ngủ
    msg2 = "Mấy hôm nay mình toàn trằn trọc mất ngủ thôi, mỗi đêm chỉ chợp mắt được tầm 3-4 tiếng là tỉnh rồi."
    print(f"\n" + "-" * 75)
    print(f"[LƯỢT 2] Sinh viên: \"{msg2}\"")
    r2 = client.post("/api/chat", json={"message": msg2, "conversation_id": conv_id})
    assert r2.status_code == 200
    d2 = r2.json()

    print(f"\n🤖 CareMindAI phản hồi:")
    print(f"\"{d2['message']}\"")
    print(f"\n📊 Trạng thái: Has Assessment = {d2.get('assessment') is not None} | Slot% = {d2.get('slot_completion_percentage')}%")

    time.sleep(3.5)

    # LƯỢT 3: Trả lời về Ngành học & Ăn uống
    msg3 = "Thực sự mình thấy chán nản ngành này lắm, không thấy hợp chút nào, ăn uống thì cũng bỏ bữa thất thường."
    print(f"\n" + "-" * 75)
    print(f"[LƯỢT 3] Sinh viên: \"{msg3}\"")
    r3 = client.post("/api/chat", json={"message": msg3, "conversation_id": conv_id})
    assert r3.status_code == 200
    d3 = r3.json()

    print(f"\n🤖 CareMindAI phản hồi:")
    print(f"\"{d3['message']}\"")
    print(f"\n📊 Trạng thái: Has Assessment = {d3.get('assessment') is not None}")
    if d3.get("assessment"):
        a = d3["assessment"]
        print(f"🔥 [KÍCH HOẠT ML THÀNH CÔNG]: Risk Level = {a.get('risk_level')} ({a.get('risk_percentage')}) | Top Factors = {a.get('top_factors')}")

if __name__ == "__main__":
    test_subtle_probing()
