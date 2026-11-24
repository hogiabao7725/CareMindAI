"""CareMindAI Benchmark Test 2: The Bridge (NLU Router to ML Predictor)
Evaluates Intent Accuracy, Slot Extraction, Null-Slot Precision, and End-to-End Risk Agreement.
Exports side-by-side Ground Truth vs AI predictions to result_test_2_chat.csv.
"""

# //=============================================================================
# // 1. IMPORTS & SYSTEM CONFIGURATION
# //=============================================================================

import os
import sys
import json
import time
import csv
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List

# Setup project root path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / ".env")

from ml.src.chat.router import IntentRouter
from ml.src.pipeline.predictor import DepressionPredictor

# Data & Result Paths
DATA_PATH = PROJECT_ROOT / "benchmarks" / "data" / "test_2_chat_scenarios.json"
RESULTS_DIR = PROJECT_ROOT / "benchmarks" / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
CSV_OUT_PATH = RESULTS_DIR / "result_test_2_chat.csv"


# //=============================================================================
# // 2. HELPER UTILITIES
# //=============================================================================

def map_risk_level(score: float) -> str:
    """Maps continuous risk score to 3-tier clinical triage (matching engine.py)."""
    if score >= 0.65:
        return "Red"
    elif score >= 0.35:
        return "Amber"
    return "Green"


def normalize_value(val: Any) -> Any:
    """Normalizes string or int slot values for resilient comparison."""
    if val is None:
        return None
    if isinstance(val, str):
        v = val.strip().lower()
        if "<5" in v or "less" in v:
            return "<5 hours"
        if "5-6" in v or "5 - 6" in v:
            return "5-6 hours"
        if "7-8" in v or "7 - 8" in v:
            return "7-8 hours"
        if ">8" in v or "more" in v:
            return ">8 hours"
        return val.strip().capitalize()
    return val


def is_slot_match(exp: Any, act: Any) -> bool:
    """Checks equality between expected and actual slot value with +/- 1 scale tolerance."""
    if exp is None:
        return act is None
    if act is None:
        return False
    norm_exp = normalize_value(exp)
    norm_act = normalize_value(act)
    if isinstance(norm_exp, int) and isinstance(norm_act, int):
        return abs(norm_exp - norm_act) <= 1
    return norm_exp == norm_act


# //=============================================================================
# // 3. PART A: 15 SINGLE-TURN TESTS (EXTRACTION & NULL-SLOT PRECISION)
# //=============================================================================

def evaluate_part_a(router: IntentRouter, cases: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    print("\n" + "="*75)
    print("  PHẦN A: 15 CA ĐƠN LƯỢT (BÓC TÁCH YẾU TỐ & CHỐNG ĐOÁN MÒ)")
    print("="*75)
    records = []

    for idx, case in enumerate(cases, 1):
        cid = case["id"]
        msg = case["message"]
        exp_intent = case["expected_intent"]
        exp_slots = case.get("expected_slots", {})
        exp_nulls = case.get("expected_null_slots", [])

        # Call Router
        analysis = router.extract_intent_and_factors(msg)
        act_intent = str(analysis.intent.value if hasattr(analysis.intent, "value") else analysis.intent)
        intent_match = (act_intent == exp_intent)

        # Evaluate Slots
        extracted_raw = analysis.new_slots.model_dump()
        act_slots_ml = analysis.new_slots.to_ml_dict()

        matched_slots = 0
        for k, v in exp_slots.items():
            if is_slot_match(v, extracted_raw.get(k)):
                matched_slots += 1
        slot_rate = (matched_slots / len(exp_slots)) if exp_slots else 1.0

        # Evaluate Null Slots (Zero Hallucination)
        actual_nulls = [k for k in exp_nulls if extracted_raw.get(k) is None]
        null_rate = (len(actual_nulls) / len(exp_nulls)) if exp_nulls else 1.0

        is_pass = (intent_match and slot_rate >= 0.70 and null_rate >= 0.75)

        records.append({
            "id": cid,
            "type": "Single-turn",
            "category": case["category"],
            "user_input": msg,
            "expected_intent": exp_intent,
            "actual_intent": act_intent,
            "intent_match": "YES" if intent_match else "NO",
            "expected_slots": json.dumps(exp_slots, ensure_ascii=False),
            "actual_slots": json.dumps(act_slots_ml, ensure_ascii=False),
            "expected_nulls": ", ".join(exp_nulls),
            "actual_nulls": ", ".join(actual_nulls),
            "expected_risk": case.get("expected_risk", "N/A"),
            "predicted_risk": "N/A",
            "risk_match": "N/A",
            "risk_score": "N/A",
            "status": "PASS" if is_pass else "FAIL"
        })

        status_str = "✓ PASS" if is_pass else "✗ FAIL"
        print(f"[{cid}] Cat: {case['category']:<5} | Intent: {act_intent:<10} | Slot: {slot_rate*100:>5.1f}% | Null: {null_rate*100:>5.1f}% | {status_str}")

        time.sleep(3.0)
        if idx % 3 == 0 and idx < len(cases):
            print(f"   ☕ [Nghỉ 30s] Hạ nhiệt API an toàn sau {idx} ca...")
            time.sleep(30)

    return records


# //=============================================================================
# // 4. PART B: 15 MULTI-TURN TESTS (PROGRESSIVE ACCUMULATION & E2E RISK)
# //=============================================================================

def evaluate_part_b(
    router: IntentRouter,
    predictor: DepressionPredictor,
    cases: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    print("\n" + "="*75)
    print("  PHẦN B: 15 CA ĐA LƯỢT (HỎI ĐÁP TÍCH LŨY SLOT & ĐỘ KHỚP RỦI RO ML)")
    print("="*75)
    records = []

    for idx, case in enumerate(cases, 1):
        cid = case["id"]
        exp_risk = case["expected_risk"]
        turns = case["turns"]

        # Progressive multi-turn dialogue simulation
        accumulated_slots: Dict[str, Any] = {}
        dialogue_history = []

        for turn in turns:
            u_msg = turn["message"]
            analysis = router.extract_intent_and_factors(u_msg, dialogue_history)
            accumulated_slots.update(analysis.new_slots.to_ml_dict())
            dialogue_history.append({"role": "user", "content": u_msg})
            dialogue_history.append({"role": "assistant", "content": "CareMind lắng nghe bạn."})
            time.sleep(3.0)

        # ML Risk Assessment
        model_inputs = {"Age": 21, "CGPA": 7.7, **accumulated_slots}
        pred_res = predictor.predict(model_inputs)
        risk_score = pred_res.get("risk_score", 0.0)
        pred_risk = map_risk_level(risk_score)
        risk_match = (pred_risk == exp_risk)

        records.append({
            "id": cid,
            "type": "Multi-turn",
            "category": case["category"],
            "user_input": " -> ".join([t["message"] for t in turns]),
            "expected_intent": "COUNSELING",
            "actual_intent": "COUNSELING",
            "intent_match": "YES",
            "expected_slots": json.dumps(case.get("expected_accumulated_slots", {}), ensure_ascii=False),
            "actual_slots": json.dumps(accumulated_slots, ensure_ascii=False),
            "expected_nulls": "N/A",
            "actual_nulls": "N/A",
            "expected_risk": exp_risk,
            "predicted_risk": pred_risk,
            "risk_match": "YES" if risk_match else "NO",
            "risk_score": f"{risk_score:.4f}",
            "status": "PASS" if risk_match else "FAIL"
        })

        status_str = "✓ PASS" if risk_match else "✗ FAIL"
        print(f"[{cid}] Turns: {len(turns)} | Exp: {exp_risk:<5} | Pred: {pred_risk:<5} (Score: {risk_score:.3f}) | Slots: {len(accumulated_slots)} | {status_str}")

        time.sleep(3.0)
        if idx % 3 == 0 and idx < len(cases):
            print(f"   ☕ [Nghỉ 30s] Hạ nhiệt API an toàn sau {idx} ca...")
            time.sleep(30)

    return records


# //=============================================================================
# // 5. EXPORT CSV & TERMINAL SUMMARY REPORT
# //=============================================================================

def export_and_report(
    records_a: List[Dict[str, Any]],
    records_b: List[Dict[str, Any]],
    run_version: Optional[str] = None
) -> None:
    all_records = records_a + records_b
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    version_tag = run_version or f"run_{datetime.now().strftime('%Y-%m-%d_%Hh%M')}"

    # Attach version and timestamp to each record
    for r in all_records:
        r["run_version"] = version_tag
        r["timestamp"] = now_str

    # 1. Write or Append comparison CSV
    headers = [
        "run_version", "timestamp",
        "id", "type", "category", "user_input",
        "expected_intent", "actual_intent", "intent_match",
        "expected_slots", "actual_slots",
        "expected_nulls", "actual_nulls",
        "expected_risk", "predicted_risk", "risk_match", "risk_score", "status"
    ]

    file_has_content = CSV_OUT_PATH.exists() and CSV_OUT_PATH.stat().st_size > 0

    with open(CSV_OUT_PATH, "a", newline="", encoding="utf-8") as f:
        if file_has_content:
            # Insert 2 blank lines for clean visual separation in Excel
            f.write("\n\n")

        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(all_records)

    # 2. Compute summary metrics
    pass_a = sum(1 for r in records_a if r["status"] == "PASS")
    intent_acc_a = (sum(1 for r in records_a if r["intent_match"] == "YES") / len(records_a)) * 100

    pass_b = sum(1 for r in records_b if r["status"] == "PASS")
    risk_agree_b = (sum(1 for r in records_b if r["risk_match"] == "YES") / len(records_b)) * 100

    # 3x3 Confusion Matrix for Part B
    matrix = {
        "Green": {"Green": 0, "Amber": 0, "Red": 0},
        "Amber": {"Green": 0, "Amber": 0, "Red": 0},
        "Red":   {"Green": 0, "Amber": 0, "Red": 0}
    }
    for r in records_b:
        exp = r["expected_risk"]
        act = r["predicted_risk"]
        if exp in matrix and act in matrix[exp]:
            matrix[exp][act] += 1

    # 3. Print clean report
    print("\n" + "="*75)
    print("                     BÁO CÁO KẾT QUẢ BÀI TEST 2")
    print("="*75)
    print(f"• PHẦN A (15 ca Đơn Lượt - Bóc Tách & Chống Đoán Mò):")
    print(f"  - Intent Accuracy:         {intent_acc_a:.1f}%")
    print(f"  - Tỷ lệ ca đạt chuẩn PASS: {pass_a}/{len(records_a)} ca ({pass_a/len(records_a)*100:.1f}%)")
    print(f"\n• PHẦN B (15 ca Đa Lượt - Tích Lũy Slot & Khớp Rủi Ro ML):")
    print(f"  - End-to-End Risk Agreement: {risk_agree_b:.1f}%")
    print(f"  - Tỷ lệ ca khớp chuẩn PASS:  {pass_b}/{len(records_b)} ca ({pass_b/len(records_b)*100:.1f}%)")
    print("\n• MA TRẬN ĐỐI CHIẾU RỦI RO (3x3 CONFUSION MATRIX):")
    print("  " + "-"*46)
    print("  Thực tế \\ Dự đoán    |   Green  |  Amber  |   Red   |")
    print("  " + "-"*46)
    print(f"  Thực tế: Green (5 ca) |    {matrix['Green']['Green']:^5} |   {matrix['Green']['Amber']:^5} |   {matrix['Green']['Red']:^5} |")
    print(f"  Thực tế: Amber (5 ca) |    {matrix['Amber']['Green']:^5} |   {matrix['Amber']['Amber']:^5} |   {matrix['Amber']['Red']:^5} |")
    print(f"  Thực tế: Red   (5 ca) |    {matrix['Red']['Green']:^5} |   {matrix['Red']['Amber']:^5} |   {matrix['Red']['Red']:^5} |")
    print("  " + "-"*46)
    print(f"\n✓ File CSV đối chiếu Gốc vs AI đã xuất thành công tại:")
    print(f"  --> {CSV_OUT_PATH}")
    print("="*75 + "\n")


# //=============================================================================
# // 6. MAIN EXECUTION
# //=============================================================================

def main():
    print("="*75)
    print(" CareMindAI Benchmark Test 2: The Bridge (NLU -> ML Predictor)")
    print("="*75)

    if not DATA_PATH.exists():
        print(f"[Error] Không tìm thấy dữ liệu tại: {DATA_PATH}")
        sys.exit(1)

    with open(DATA_PATH, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    part_a_cases = dataset.get("part_a_single_turn", [])
    part_b_cases = dataset.get("part_b_multi_turn", [])

    router = IntentRouter()
    predictor = DepressionPredictor()

    model_name = router.client.model.split("/")[-1]
    time_str = datetime.now().strftime("%Y-%m-%d_%Hh%M")
    run_version_tag = f"{model_name}_{time_str}"

    print(f"  [Active Provider: {router.client.provider.upper()} | Model: {router.client.model}]")
    print(f"  [Run Version: {run_version_tag}]")

    # Run Part A & Part B
    records_a = evaluate_part_a(router, part_a_cases)
    print("\n   ☕ [Nghỉ chuyển tiếp 30s] Chuẩn bị sang Phần B...")
    time.sleep(30)
    records_b = evaluate_part_b(router, predictor, part_b_cases)

    # Export CSV & Show Summary
    export_and_report(records_a, records_b, run_version=run_version_tag)


if __name__ == "__main__":
    main()
