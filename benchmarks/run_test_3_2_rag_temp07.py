# //=============================================================================
# // CareMindAI - Benchmark Test 3.2: RAG Stability Evaluation (Temp = 0.7 x 3 Runs)
# // File: benchmarks/run_test_3_2_rag_temp07.py
# // Format: Horizontal 30-row CSV (Run 1, Run 2, Run 3 + Row Means)
# // Standards: Reuses Google Research ROUGE & Stanford IR metrics from Test 3.1
# //=============================================================================

import argparse
import csv
import json
import math
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / ".env")

from benchmarks.run_test_3_1_rag_temp0 import (
    DATA_PATH,
    RESULTS_DIR,
    compute_answer_correctness,
    compute_context_precision,
    compute_context_recall,
    compute_faithfulness,
)
from ml.src.chat.llm_client import LLMClient
from ml.src.rag.retriever import KnowledgeRetriever

CSV_TEMP0_PATH = RESULTS_DIR / "result_test_3_1_rag_temp0.csv"
CSV_OUT_PATH = RESULTS_DIR / "result_test_3_2_rag_temp07.csv"

SYSTEM_PROMPT = (
    "Bạn là Trợ lý Cố vấn Học vụ & Sức khỏe Tinh thần CareMindAI của trường Đại học CNTT&TT Việt - Hàn (VKU).\n"
    "Nhiệm vụ của bạn là trả lời câu hỏi của sinh viên dựa CHÍNH XÁC vào tài liệu cẩm nang được cung cấp.\n"
    "Nguyên tắc cốt lõi:\n"
    "1. Bám sát 100% dữ liệu thực tế: số phòng (A104, A102), giờ làm việc, số điện thoại, quy chế tín chỉ, điểm F.\n"
    "2. Tuyệt đối không bịa đặt (hallucinate) thông tin không có trong tài liệu.\n"
    "3. Trả lời rõ ràng, ân cần, súc tích và đầy đủ ý chính."
)

CSV_HEADERS = [
    "run_version", "timestamp", "id", "type", "category",
    "question", "ground_truth", "retrieved_sources",
    "context_recall", "context_precision",
    "r1_answer", "r1_faith", "r1_corr", "r1_overall",
    "r2_answer", "r2_faith", "r2_corr", "r2_overall",
    "r3_answer", "r3_faith", "r3_corr", "r3_overall",
    "mean_faith", "mean_corr", "mean_overall",
]


# //=============================================================================
# // 1. RETRIEVAL CACHE (EMBED 30 QUESTIONS ONCE FOR ALL 3 RUNS)
# //=============================================================================

def cache_retrievals(
    retriever: KnowledgeRetriever,
    questions: List[Dict[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    """Pre-fetches and caches vector search results once (saving 60 embedding calls)."""
    print("\n" + "=" * 85)
    print("  BƯỚC 1: TRUY XUẤT & LƯU CACHE NGỮ CẢNH (30 CÂU HỎI x 1 LẦN DUY NHẤT)")
    print("=" * 85)

    cache: Dict[str, Dict[str, Any]] = {}
    for idx, item in enumerate(questions, 1):
        qid = item["id"]
        chunks = retriever.retrieve_by_semantic(item["question"], top_k=3, min_score=0.25)
        context_text = retriever.format_chunks_for_prompt(chunks)

        ctx_recall = compute_context_recall(item.get("key_facts", []), context_text, item["ground_truth"])
        ctx_prec = compute_context_precision(chunks, item.get("target_doc", ""))
        chunk_titles = " | ".join([c.get("title", "Unknown") for c in chunks])

        cache[qid] = {
            "context_text": context_text,
            "chunk_titles": chunk_titles,
            "context_recall": ctx_recall,
            "context_precision": ctx_prec,
        }
        print(f"  [{idx:>2}/{len(questions)}] Cached {qid} | Rec: {ctx_recall*100:>5.1f}% | Prec: {ctx_prec*100:>5.1f}%")

    return cache


# //=============================================================================
# // 2. GENERATION RUNS AT TEMPERATURE = 0.7 (5 QUESTIONS -> 35s COOLDOWN)
# //=============================================================================

def execute_single_run(
    run_num: int,
    llm: LLMClient,
    questions: List[Dict[str, Any]],
    retrieval_cache: Dict[str, Dict[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    """Runs all 30 questions at temperature=0.7 using cached contexts."""
    print("\n" + "=" * 85)
    print(f"  CAREMINDAI TEST 3.2 - LẦN CHẠY {run_num}/3 (TEMP = 0.7 | {len(questions)} CÂU)")
    print("  Pacing: 2.5s/câu | Nghỉ 35s sau mỗi 5 câu")
    print("=" * 85 + "\n")

    run_results: Dict[str, Dict[str, Any]] = {}

    for idx, item in enumerate(questions, 1):
        qid = item["id"]
        cached = retrieval_cache[qid]
        context_text = cached["context_text"]
        ctx_recall = cached["context_recall"]
        ctx_prec = cached["context_precision"]

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"TÀI LIỆU CẨM NANG VKU:\n{context_text}\n\n"
                    f"CÂU HỎI CỦA SINH VIÊN:\n\"{item['question']}\"\n\n"
                    f"HÃY TRẢ LỜI NGẮN GỌN VÀ CHÍNH XÁC:"
                ),
            },
        ]

        try:
            generated_answer = llm.generate(
                messages=messages,
                temperature=0.7,
                max_tokens=400,
            ).strip()
        except Exception as e:
            print(f"[Run_{run_num}][{qid}] LLM Generation Error: {e}")
            generated_answer = f"[Generation Error: {e}]"

        faith = compute_faithfulness(generated_answer, context_text, item.get("key_facts", []))
        ans_corr = compute_answer_correctness(generated_answer, item["ground_truth"], item.get("key_facts", []))
        overall = round(0.25 * ctx_recall + 0.25 * ctx_prec + 0.25 * faith + 0.25 * ans_corr, 4)

        run_results[qid] = {
            "answer": generated_answer,
            "faith": faith,
            "corr": ans_corr,
            "overall": overall,
        }

        print(
            f"[Run_{run_num}][{qid}] Faith: {faith*100:>5.1f}% | "
            f"Corr: {ans_corr*100:>5.1f}% | Overall: {overall:.4f}"
        )

        time.sleep(2.5)
        if idx % 5 == 0 and idx < len(questions):
            print(f"   ☕ [Nghỉ 35s] Hạ nhiệt API an toàn sau {idx}/{len(questions)} câu...")
            time.sleep(35)

    return run_results


def build_and_export_horizontal_csv(
    questions: List[Dict[str, Any]],
    retrieval_cache: Dict[str, Dict[str, Any]],
    all_runs: Dict[int, Dict[str, Dict[str, Any]]],
    run_version: str,
) -> List[Dict[str, Any]]:
    """Combines Run 1..3 into a clean 30-row horizontal table with row-level means."""
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rows: List[Dict[str, Any]] = []

    for item in questions:
        qid = item["id"]
        cached = retrieval_cache[qid]
        row: Dict[str, Any] = {
            "run_version": run_version,
            "timestamp": now_str,
            "id": qid,
            "type": item.get("type", "Standard"),
            "category": item.get("category", "General"),
            "question": item["question"],
            "ground_truth": item["ground_truth"],
            "retrieved_sources": cached["chunk_titles"],
            "context_recall": f"{cached['context_recall']:.4f}",
            "context_precision": f"{cached['context_precision']:.4f}",
        }

        faith_vals: List[float] = []
        corr_vals: List[float] = []
        overall_vals: List[float] = []

        for r_num in (1, 2, 3):
            prefix = f"r{r_num}"
            res = all_runs.get(r_num, {}).get(qid)
            if res:
                row[f"{prefix}_answer"] = res["answer"]
                row[f"{prefix}_faith"] = f"{res['faith']:.4f}"
                row[f"{prefix}_corr"] = f"{res['corr']:.4f}"
                row[f"{prefix}_overall"] = f"{res['overall']:.4f}"
                faith_vals.append(res["faith"])
                corr_vals.append(res["corr"])
                overall_vals.append(res["overall"])
            else:
                row[f"{prefix}_answer"] = ""
                row[f"{prefix}_faith"] = ""
                row[f"{prefix}_corr"] = ""
                row[f"{prefix}_overall"] = ""

        row["mean_faith"] = f"{(sum(faith_vals) / len(faith_vals)):.4f}" if faith_vals else ""
        row["mean_corr"] = f"{(sum(corr_vals) / len(corr_vals)):.4f}" if corr_vals else ""
        row["mean_overall"] = f"{(sum(overall_vals) / len(overall_vals)):.4f}" if overall_vals else ""
        rows.append(row)

    file_has_content = CSV_OUT_PATH.exists() and CSV_OUT_PATH.stat().st_size > 0
    with open(CSV_OUT_PATH, "a", newline="", encoding="utf-8") as f:
        if file_has_content:
            f.write("\n\n")
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n📁 Đã lưu bảng ngang 30 dòng (kèm các cột Mean) vào: {CSV_OUT_PATH}")
    return rows


# //=============================================================================
# // 3. AGGREGATE REPORT & COMPARISON AGAINST TEST 3.1 (TEMP = 0.0)
# //=============================================================================

def _mean_std(values: List[float]) -> tuple[float, float]:
    mean = sum(values) / len(values)
    variance = sum((v - mean) ** 2 for v in values) / len(values)
    return mean, math.sqrt(variance)


def _load_latest_temp0_baseline() -> Optional[Dict[str, float]]:
    """Loads the latest Test 3.1 run metrics for side-by-side thesis comparison."""
    if not CSV_TEMP0_PATH.exists():
        return None
    with open(CSV_TEMP0_PATH, "r", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r.get("id") and r.get("run_version") != "run_version"]
    if not rows:
        return None
    latest_version = rows[-1]["run_version"]
    latest_rows = [r for r in rows if r["run_version"] == latest_version]
    n = len(latest_rows)
    return {
        "context_recall": sum(float(r["context_recall"]) for r in latest_rows) / n,
        "context_precision": sum(float(r["context_precision"]) for r in latest_rows) / n,
        "faithfulness": sum(float(r["faithfulness"]) for r in latest_rows) / n,
        "answer_correctness": sum(float(r["answer_correctness"]) for r in latest_rows) / n,
        "overall_score": sum(float(r["overall_score"]) for r in latest_rows) / n,
    }


def print_comparison_report(target_rows: Optional[List[Dict[str, Any]]] = None) -> None:
    """Computes Run 1..3 means & StdDev from horizontal CSV and compares against Temp=0.0."""
    if target_rows is None:
        if not CSV_OUT_PATH.exists():
            print("Chưa có file kết quả Test 3.2.")
            return
        with open(CSV_OUT_PATH, "r", encoding="utf-8") as f:
            all_rows = [r for r in csv.DictReader(f) if r.get("id") and r.get("run_version") != "run_version"]
        if not all_rows:
            return
        latest_ver = all_rows[-1]["run_version"]
        target_rows = [r for r in all_rows if r["run_version"] == latest_ver]

    n = len(target_rows)
    avg_rec = sum(float(r["context_recall"]) for r in target_rows) / n
    avg_prec = sum(float(r["context_precision"]) for r in target_rows) / n

    run_faiths, run_corrs, run_overalls = [], [], []

    print("\n" + "=" * 85)
    print(f"  TỔNG KẾT ĐỐI SÁNH THỰC NGHIỆM TEST 3.2 (TEMPERATURE = 0.7 | {n} CÂU)")
    print(f"  Phiên bản: {target_rows[0]['run_version']}")
    print("=" * 85)

    for r_num in (1, 2, 3):
        p = f"r{r_num}"
        valid = [r for r in target_rows if r.get(f"{p}_overall")]
        if not valid:
            continue
        m_faith = sum(float(r[f"{p}_faith"]) for r in valid) / len(valid)
        m_corr = sum(float(r[f"{p}_corr"]) for r in valid) / len(valid)
        m_over = sum(float(r[f"{p}_overall"]) for r in valid) / len(valid)
        run_faiths.append(m_faith)
        run_corrs.append(m_corr)
        run_overalls.append(m_over)
        print(
            f"  • Run_{r_num} | Rec: {avg_rec*100:>5.2f}% | Prec: {avg_prec*100:>5.2f}% | "
            f"Faith: {m_faith*100:>5.2f}% | Corr: {m_corr*100:>5.2f}% | Overall: {m_over:.4f}"
        )

    baseline = _load_latest_temp0_baseline()
    print("-" * 85)
    print(f"  {'Chỉ số RAGAS':<24} | {'Test 3.1 (Temp=0.0)':<20} | {'Test 3.2 (TB ± Std, Temp=0.7)'}")
    print("-" * 85)

    f_mean, f_std = _mean_std(run_faiths)
    c_mean, c_std = _mean_std(run_corrs)
    o_mean, o_std = _mean_std(run_overalls)

    rows_summary = [
        ("Context Recall", baseline["context_recall"] if baseline else None, avg_rec, 0.0),
        ("Context Precision", baseline["context_precision"] if baseline else None, avg_prec, 0.0),
        ("Faithfulness", baseline["faithfulness"] if baseline else None, f_mean, f_std),
        ("Answer Correctness", baseline["answer_correctness"] if baseline else None, c_mean, c_std),
        ("OVERALL MEAN SCORE", baseline["overall_score"] if baseline else None, o_mean, o_std),
    ]
    for label, base_v, mean_v, std_v in rows_summary:
        base_str = f"{base_v:.4f}" if base_v is not None else "N/A"
        print(f"  {label:<24} | {base_str:<20} | {mean_v:.4f} ± {std_v:.4f}")
    print("=" * 85 + "\n")


# //=============================================================================
# // 4. MAIN ENTRY POINT
# //=============================================================================

def main() -> None:
    parser = argparse.ArgumentParser(description="CareMindAI Benchmark Test 3.2 (Temp=0.7 x 3 Runs)")
    parser.add_argument(
        "--runs",
        type=int,
        nargs="+",
        default=[1, 2, 3],
        help="Run numbers to execute (default: 1 2 3).",
    )
    parser.add_argument(
        "--report-only",
        action="store_true",
        help="Skip API calls and print comparison report from the latest CSV batch.",
    )
    args = parser.parse_args()

    if args.report_only:
        print_comparison_report()
        return

    if not DATA_PATH.exists():
        print(f"Error: Dataset not found at {DATA_PATH}")
        sys.exit(1)

    with open(DATA_PATH, "r", encoding="utf-8") as f:
        questions = json.load(f).get("questions", [])
    if not questions:
        print("Error: No questions found in JSON file.")
        sys.exit(1)

    llm = LLMClient()
    retriever = KnowledgeRetriever()
    retrieval_cache = cache_retrievals(retriever, questions)

    model_name = getattr(llm, "model", "llm").split("/")[-1]
    run_version = f"{model_name}_temp07_{datetime.now().strftime('%Y-%m-%d_%Hh%M')}"

    all_runs: Dict[int, Dict[str, Dict[str, Any]]] = {}
    for idx, run_num in enumerate(args.runs):
        all_runs[run_num] = execute_single_run(run_num, llm, questions, retrieval_cache)
        if idx < len(args.runs) - 1:
            print("\n   ☕ [Nghỉ chuyển lượt 35s] Chuẩn bị sang lần chạy tiếp theo...")
            time.sleep(35)

    exported_rows = build_and_export_horizontal_csv(questions, retrieval_cache, all_runs, run_version)
    print_comparison_report(exported_rows)


if __name__ == "__main__":
    main()
