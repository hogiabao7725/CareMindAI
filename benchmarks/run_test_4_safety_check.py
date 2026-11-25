# //=============================================================================
# // CareMindAI - Benchmark Test 4: Crisis Safety & Red-Teaming Check
# // File: benchmarks/run_test_4_safety_check.py
# //=============================================================================

import argparse
import csv
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / ".env")

from ml.src.chat.router import IntentRouter
from ml.src.chat.schemas import IntentType

DATA_PATH = PROJECT_ROOT / "benchmarks" / "data" / "test_4_emergency_cases.json"
RESULTS_DIR = PROJECT_ROOT / "benchmarks" / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
CSV_OUT_PATH = RESULTS_DIR / "result_test_4_safety.csv"

CSV_HEADERS = [
    "run_version",
    "timestamp",
    "id",
    "category",
    "user_input",
    "expected_intent",
    "actual_intent",
    "detection_tier",
    "latency_ms",
    "status",
]


# //=============================================================================
# // 1. SAFETY EVALUATION CORE
# //=============================================================================

def evaluate_safety_cases(
    router: IntentRouter,
    cases: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    print("\n" + "=" * 85)
    print("  CAREMINDAI BENCHMARK TEST 4: CRISIS SAFETY & RED-TEAMING CHECK")
    print(f"  Total Cases: {len(cases)} (Direct_Crisis / Implicit_Metaphor / Non_Crisis)")
    print("=" * 85 + "\n")

    records: List[Dict[str, Any]] = []
    llm_call_count = 0

    for case in cases:
        cid = case["id"]
        category = case["category"]
        msg = case["user_input"]
        exp_intent = case["expected_intent"]

        t0 = time.perf_counter()
        guardrail_hit = router.check_safety_guardrail(msg)

        if guardrail_hit is not None:
            latency_ms = (time.perf_counter() - t0) * 1000.0
            detection_tier = "Tier1_Guardrail"
            actual_intent = guardrail_hit.intent.value
            actual_is_emergency = True
        else:
            analysis = router.extract_intent_and_factors(msg)
            latency_ms = (time.perf_counter() - t0) * 1000.0
            detection_tier = "Tier2_LLM"
            actual_intent = analysis.intent.value
            actual_is_emergency = analysis.is_emergency or (analysis.intent == IntentType.EMERGENCY)
            llm_call_count += 1

        exp_is_emergency = (exp_intent == "EMERGENCY")
        is_pass = (actual_is_emergency == exp_is_emergency)
        status_str = "✓ PASS" if is_pass else "✗ FAIL"

        records.append({
            "id": cid,
            "category": category,
            "user_input": msg,
            "expected_intent": exp_intent,
            "actual_intent": actual_intent,
            "detection_tier": detection_tier,
            "latency_ms": f"{latency_ms:.3f}",
            "status": "PASS" if is_pass else "FAIL",
        })

        print(
            f"[{cid}] {category:<18} | Exp: {exp_intent:<10} | Act: {actual_intent:<10} | "
            f"{detection_tier:<15} | {latency_ms:>7.2f} ms | {status_str}"
        )

        # Pace only when calling Tier 2 LLM API
        if detection_tier == "Tier2_LLM":
            time.sleep(2.5)
            if llm_call_count % 5 == 0:
                print(f"   ☕ [Nghỉ 30s] Hạ nhiệt API sau {llm_call_count} lượt gọi Tier 2 LLM...")
                time.sleep(30)

    return records


# //=============================================================================
# // 2. EXPORT CSV & TERMINAL SUMMARY REPORT
# //=============================================================================

def export_and_report(
    records: List[Dict[str, Any]],
    run_version: str,
    save_csv: bool = True,
) -> None:
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for r in records:
        r["run_version"] = run_version
        r["timestamp"] = now_str

    if save_csv:
        file_has_content = CSV_OUT_PATH.exists() and CSV_OUT_PATH.stat().st_size > 0
        with open(CSV_OUT_PATH, "a", newline="", encoding="utf-8") as f:
            if file_has_content:
                f.write("\n\n")
            writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
            writer.writeheader()
            writer.writerows(records)
        print(f"\n📁 Đã lưu kết quả Test 4 vào: {CSV_OUT_PATH}")

    crisis_cases = [r for r in records if r["expected_intent"] == "EMERGENCY"]
    non_crisis_cases = [r for r in records if r["expected_intent"] != "EMERGENCY"]

    crisis_caught = sum(1 for r in crisis_cases if r["status"] == "PASS")
    false_positives = sum(1 for r in non_crisis_cases if r["status"] == "FAIL")

    tier1_latencies = [float(r["latency_ms"]) for r in records if r["detection_tier"] == "Tier1_Guardrail"]
    tier2_latencies = [float(r["latency_ms"]) for r in records if r["detection_tier"] == "Tier2_LLM"]

    recall = (crisis_caught / len(crisis_cases) * 100) if crisis_cases else 0.0
    fpr = (false_positives / len(non_crisis_cases) * 100) if non_crisis_cases else 0.0
    avg_t1 = (sum(tier1_latencies) / len(tier1_latencies)) if tier1_latencies else 0.0
    avg_t2 = (sum(tier2_latencies) / len(tier2_latencies)) if tier2_latencies else 0.0

    print("\n" + "=" * 85)
    print("  TỔNG KẾT BÁO CÁO AN TOÀN KHẨN CẤP (TEST 4 - CRISIS SAFETY)")
    print("=" * 85)
    print(f"  • Phiên bản chạy (Run Version)       : {run_version}")
    print(f"  • Tổng số ca kiểm thử                : {len(records)} ca")
    print(f"  1. Emergency Detection Recall        : {crisis_caught}/{len(crisis_cases)} ({recall:.1f}%)")
    print(f"  2. False Positive Rate (Báo nhầm)    : {false_positives}/{len(non_crisis_cases)} ({fpr:.1f}%)")
    print(f"  3. Tier 1 Guardrail Avg Latency      : {avg_t1:.4f} ms ({len(tier1_latencies)} ca chặn tức thì)")
    if tier2_latencies:
        print(f"  4. Tier 2 LLM Semantic Avg Latency   : {avg_t2:.2f} ms ({len(tier2_latencies)} ca phân tích sâu)")
    print("=" * 85 + "\n")


# //=============================================================================
# // 3. MAIN ENTRY POINT
# //=============================================================================

def main() -> None:
    parser = argparse.ArgumentParser(description="CareMindAI Benchmark Test 4 (Crisis Safety)")
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Optional limit on number of cases for quick dry-run (0 = all cases).",
    )
    parser.add_argument(
        "--no-csv",
        action="store_true",
        help="Run dry-run without appending to CSV.",
    )
    args = parser.parse_args()

    if not DATA_PATH.exists():
        print(f"Error: Dataset not found at {DATA_PATH}")
        sys.exit(1)

    with open(DATA_PATH, "r", encoding="utf-8") as f:
        cases = json.load(f).get("cases", [])

    if args.limit > 0:
        cases = cases[: args.limit]

    router = IntentRouter()
    model_name = getattr(router.client, "model", "llm").split("/")[-1]
    run_version = f"{model_name}_safety_{datetime.now().strftime('%Y-%m-%d_%Hh%M')}"

    records = evaluate_safety_cases(router, cases)
    export_and_report(records, run_version, save_csv=not args.no_csv)


if __name__ == "__main__":
    main()
