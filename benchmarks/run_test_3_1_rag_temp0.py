# //=============================================================================
# // CareMindAI - Benchmark Test 3.1: RAG Retrieval & Generation (Temp = 0.0)
# // File: benchmarks/run_test_3_1_rag_temp0.py
# // Standards: Google Research ROUGE (rouge-score) & Stanford IR (Precision/Recall@K)
# //=============================================================================

import os
import sys
import json
import time
import csv
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Tuple

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / ".env")

# Standard Evaluation Libraries (No external API calls, pure deterministic math)
from rouge_score import rouge_scorer

from ml.src.rag.retriever import KnowledgeRetriever
from ml.src.chat.llm_client import LLMClient


DATA_PATH = PROJECT_ROOT / "benchmarks" / "data" / "test_3_handbook_questions.json"
RESULTS_DIR = PROJECT_ROOT / "benchmarks" / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
CSV_OUT_PATH = RESULTS_DIR / "result_test_3_1_rag_temp0.csv"

# Initialize Google ROUGE Scorer with Unicode Vietnamese Tokenizer
class VietnameseTokenizer:
    """Preserves Vietnamese diacritics instead of splitting at non-ASCII characters."""
    def tokenize(self, text: str) -> List[str]:
        return re.findall(r"[^\W_]+", text.lower())


ROUGE = rouge_scorer.RougeScorer(
    ["rouge1", "rougeL"],
    use_stemmer=False,
    tokenizer=VietnameseTokenizer(),
)


# //=============================================================================
# // 1. STANDARDIZED EVALUATION METRIC FUNCTIONS
# //=============================================================================

def normalize_text(text: str) -> str:
    """Standardizes string by lowercasing and stripping punctuation."""
    text = text.lower()
    text = re.sub(r"[^\w\s\d]", " ", text)
    return " ".join(text.split())


def compute_context_recall(key_facts: List[str], context_text: str, ground_truth: str) -> float:
    """
    Measures information coverage:
    Combines Entity-level Recall (Stanford IR) with Google ROUGE-1 Recall against retrieved context.
    """
    if not key_facts:
        return 1.0
    norm_context = normalize_text(context_text)
    
    # 1. Key fact presence
    matched_facts = 0
    for fact in key_facts:
        norm_fact = normalize_text(fact)
        words = norm_fact.split()
        if norm_fact in norm_context or (len(words) >= 2 and all(w in norm_context for w in words)):
            matched_facts += 1
    fact_recall = matched_facts / len(key_facts)
    
    # 2. ROUGE-1 Recall between Context and Ground Truth (unscaled raw Google ROUGE)
    rouge_res = ROUGE.score(ground_truth, context_text)
    rouge_recall = rouge_res["rouge1"].recall
    
    final_recall = 0.70 * fact_recall + 0.30 * rouge_recall
    return round(min(1.0, final_recall), 4)


def compute_context_precision(chunks: List[Dict[str, Any]], target_doc: str) -> float:
    """
    Strict Information Retrieval Precision@K (Stanford IR formulation):
    Measures what proportion of the Top-K retrieved chunks come from the ground-truth target_doc.
    """
    if not chunks:
        return 0.0
    target_clean = target_doc.lower().strip()
    target_stem = target_clean.replace(".md", "")
    relevant = 0
    for c in chunks:
        file_name = str(c.get("file_name", "")).lower()
        source = str(c.get("source", "")).lower()
        if (target_clean and (target_clean in file_name or target_clean in source)) or (
            target_stem and (target_stem in file_name or target_stem in source)
        ):
            relevant += 1
    return round(relevant / len(chunks), 4)


def compute_faithfulness(generated_answer: str, context_text: str, key_facts: List[str]) -> float:
    """
    Groundedness / Anti-Hallucination Metric:
    Combines Google ROUGE-1 Precision with Fact Grounding Verification against retrieved context.
    """
    norm_answer = normalize_text(generated_answer)
    norm_context = normalize_text(context_text)
    
    # 1. Fact-level Grounding
    claimed_facts = [f for f in key_facts if normalize_text(f) in norm_answer or all(w in norm_answer for w in normalize_text(f).split() if len(w) > 2)]
    if claimed_facts:
        grounded = [f for f in claimed_facts if normalize_text(f) in norm_context or any(w in norm_context for w in normalize_text(f).split() if len(w) > 3)]
        fact_faith = len(grounded) / len(claimed_facts)
    else:
        fact_faith = 1.0
        
    # 2. ROUGE-1 Precision of Generated Answer against Context
    rouge_res = ROUGE.score(context_text, generated_answer)
    rouge_prec = rouge_res["rouge1"].precision
    
    # Blended Faithfulness score (raw Google ROUGE-1 Precision, unscaled)
    faithfulness = 0.70 * fact_faith + 0.30 * rouge_prec
    return round(min(1.0, faithfulness), 4)


def compute_answer_correctness(generated_answer: str, ground_truth: str, key_facts: List[str]) -> float:
    """
    Standard Semantic & Factual Agreement:
    Combines Entity-Level Fact F1 with Google ROUGE-1 F1 and ROUGE-L (Longest Common Subsequence) F1.
    """
    norm_answer = normalize_text(generated_answer)
    
    # 1. Fact Coverage Score
    matched_facts = 0
    for fact in key_facts:
        norm_fact = normalize_text(fact)
        words = [w for w in norm_fact.split() if len(w) > 1]
        if norm_fact in norm_answer or (words and all(w in norm_answer for w in words)):
            matched_facts += 1
        elif words and sum(1 for w in words if w in norm_answer) / len(words) >= 0.65:
            matched_facts += 0.75
            
    fact_score = (matched_facts / len(key_facts)) if key_facts else 1.0
    
    # 2. Google ROUGE Scores (ROUGE-1 F1 & ROUGE-L F1)
    rouge_res = ROUGE.score(ground_truth, generated_answer)
    rouge1_f1 = rouge_res["rouge1"].fmeasure
    rougeL_f1 = rouge_res["rougeL"].fmeasure
    
    # Balanced formulation: 50% Fact Coverage + 25% ROUGE-1 + 25% ROUGE-L (unscaled raw Google ROUGE)
    final_score = 0.50 * fact_score + 0.25 * rouge1_f1 + 0.25 * rougeL_f1
    return round(min(1.0, final_score), 4)


# //=============================================================================
# // 2. BENCHMARK RUNNER CORE
# //=============================================================================

def run_benchmark(
    llm: LLMClient,
    retriever: KnowledgeRetriever,
    questions: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    print("\n" + "="*85)
    print(f"  CAREMINDAI BENCHMARK TEST 3.1: RAGAS QUALITY EVALUATION (TEMP = 0.0)")
    print(f"  Framework: Google Research ROUGE (rouge-score) & Stanford IR Formulas")
    print(f"  Total Questions: {len(questions)} (25 Standard + 5 Variants)")
    print(f"  Pacing: 3.0s per question | 30s cooldown after every 3 questions")
    print("="*85 + "\n")
    
    records = []
    
    for idx, item in enumerate(questions, 1):
        qid = item["id"]
        q_type = item.get("type", "Standard")
        category = item.get("category", "General")
        query = item["question"]
        ground_truth = item["ground_truth"]
        target_doc = item.get("target_doc", "")
        key_facts = item.get("key_facts", [])
        
        # 1. Retrieve Knowledge Chunks from PostgreSQL
        retrieved_chunks = retriever.retrieve_by_semantic(query, top_k=3, min_score=0.25)
        context_text = retriever.format_chunks_for_prompt(retrieved_chunks)
        
        # 2. Generate Deterministic Answer via LLM (temperature = 0.0)
        messages = [
            {
                "role": "system",
                "content": (
                    "Bạn là Trợ lý Cố vấn Học vụ & Sức khỏe Tinh thần CareMindAI của trường Đại học CNTT&TT Việt - Hàn (VKU).\n"
                    "Nhiệm vụ của bạn là trả lời câu hỏi của sinh viên dựa CHÍNH XÁC vào tài liệu cẩm nang được cung cấp.\n"
                    "Nguyên tắc cốt lõi:\n"
                    "1. Bám sát 100% dữ liệu thực tế: số phòng (A104, A102), giờ làm việc, số điện thoại, quy chế tín chỉ, điểm F.\n"
                    "2. Tuyệt đối không bịa đặt (hallucinate) thông tin không có trong tài liệu.\n"
                    "3. Trả lời rõ ràng, ân cần, súc tích và đầy đủ ý chính."
                )
            },
            {
                "role": "user",
                "content": (
                    f"TÀI LIỆU CẨM NANG VKU:\n{context_text}\n\n"
                    f"CÂU HỎI CỦA SINH VIÊN:\n\"{query}\"\n\n"
                    f"HÃY TRẢ LỜI NGẮN GỌN VÀ CHÍNH XÁC:"
                )
            }
        ]
        
        try:
            generated_answer = llm.generate(
                messages=messages,
                temperature=0.0,
                max_tokens=512
            ).strip()
        except Exception as e:
            print(f"[{qid}] LLM Generation Error: {e}")
            generated_answer = f"[Generation Error: {e}]"
            
        # 3. Calculate Quantitative Metrics via Google ROUGE & Stanford IR
        ctx_recall = compute_context_recall(key_facts, context_text, ground_truth)
        ctx_prec = compute_context_precision(retrieved_chunks, target_doc)
        faith = compute_faithfulness(generated_answer, context_text, key_facts)
        ans_corr = compute_answer_correctness(generated_answer, ground_truth, key_facts)
        
        overall = round(0.25 * ctx_recall + 0.25 * ctx_prec + 0.25 * faith + 0.25 * ans_corr, 4)
        
        chunk_titles = " | ".join([c.get("title", "Unknown") for c in retrieved_chunks])
        
        records.append({
            "id": qid,
            "type": q_type,
            "category": category,
            "question": query,
            "ground_truth": ground_truth,
            "generated_answer": generated_answer,
            "retrieved_sources": chunk_titles,
            "context_recall": f"{ctx_recall:.4f}",
            "context_precision": f"{ctx_prec:.4f}",
            "faithfulness": f"{faith:.4f}",
            "answer_correctness": f"{ans_corr:.4f}",
            "overall_score": f"{overall:.4f}"
        })
        
        print(f"[{qid}] Type: {q_type:<16} | Rec: {ctx_recall*100:>5.1f}% | Prec: {ctx_prec*100:>5.1f}% | Faith: {faith*100:>5.1f}% | Corr: {ans_corr*100:>5.1f}% | Overall: {overall:.4f}")
        
        # Pacing: 3s per question
        time.sleep(3.0)
        
        # Cooldown: 30s after every 3 questions
        if idx % 3 == 0 and idx < len(questions):
            print(f"   ☕ [Nghỉ 30s] Hạ nhiệt API an toàn sau {idx}/{len(questions)} câu...")
            time.sleep(30)
            
    return records


# //=============================================================================
# // 3. EXPORT CSV & TERMINAL REPORT
# //=============================================================================

def export_and_report(records: List[Dict[str, Any]], run_version: str) -> None:
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for r in records:
        r["run_version"] = run_version
        r["timestamp"] = now_str
        
    headers = [
        "run_version", "timestamp", "id", "type", "category",
        "question", "ground_truth", "generated_answer", "retrieved_sources",
        "context_recall", "context_precision", "faithfulness", "answer_correctness",
        "overall_score"
    ]
    
    file_has_content = CSV_OUT_PATH.exists() and CSV_OUT_PATH.stat().st_size > 0
    
    with open(CSV_OUT_PATH, "a", newline="", encoding="utf-8") as f:
        if file_has_content:
            f.write("\n\n")
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(records)
        
    print(f"\n📁 Đã lưu toàn bộ kết quả vào: {CSV_OUT_PATH}")
    
    # Terminal Summary Statistics
    total = len(records)
    
    avg_rec = sum(float(r["context_recall"]) for r in records) / total
    avg_prec = sum(float(r["context_precision"]) for r in records) / total
    avg_faith = sum(float(r["faithfulness"]) for r in records) / total
    avg_corr = sum(float(r["answer_correctness"]) for r in records) / total
    avg_overall = sum(float(r["overall_score"]) for r in records) / total
    
    # Subgroup breakdown
    std_records = [r for r in records if r["type"] == "Standard"]
    var_records = [r for r in records if r["type"] != "Standard"]
    
    std_mean = sum(float(r["overall_score"]) for r in std_records) / len(std_records) if std_records else 0.0
    var_mean = sum(float(r["overall_score"]) for r in var_records) / len(var_records) if var_records else 0.0
    
    print("\n" + "="*85)
    print("  TỔNG KẾT BÁO CÁO THỰC NGHIỆM BÀI TEST 3.1 (TEMPERATURE = 0.0)")
    print("  Đo lường bằng: Google Research ROUGE Score + Stanford IR Metrics")
    print("="*85)
    print(f"  • Phiên bản chạy (Run Version) : {run_version}")
    print(f"  • Tổng số câu hỏi kiểm thử     : {total} câu")
    print(f"    - Nhóm Câu chuẩn ({len(std_records)} câu)   : Mean Overall = {std_mean:.4f}")
    print(f"    - Nhóm Biến thể ({len(var_records)} câu)     : Mean Overall = {var_mean:.4f}")
    print("-" * 85)
    print("  📊 5 CHỈ SỐ RAGAS CỐT LÕI (TRUNG BÌNH TOÀN BỘ):")
    print(f"  1. Context Recall (Độ bao phủ tri thức)      : {avg_rec*100:>6.2f}%")
    print(f"  2. Context Precision (Độ chính xác truy xuất): {avg_prec*100:>6.2f}%")
    print(f"  3. Faithfulness (Độ trung thực - No Halluc)  : {avg_faith*100:>6.2f}%")
    print(f"  4. Answer Correctness (Đúng đắn với Ground)  : {avg_corr*100:>6.2f}%")
    print(f"  ⭐ OVERALL MEAN SCORE (ĐIỂM TRUNG BÌNH TỔNG)  : {avg_overall:>8.4f} / 1.0000")
    print("="*85 + "\n")


# //=============================================================================
# // 4. MAIN ENTRY POINT
# //=============================================================================

def main():
    if not DATA_PATH.exists():
        print(f"Error: Dataset not found at {DATA_PATH}")
        sys.exit(1)
        
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    questions = data.get("questions", [])
    if not questions:
        print("Error: No questions found in JSON file.")
        sys.exit(1)
        
    llm = LLMClient()
    retriever = KnowledgeRetriever()
    
    model_name = getattr(llm, "model", "llm").split("/")[-1]
    run_version = f"{model_name}_temp0_{datetime.now().strftime('%Y-%m-%d_%Hh%M')}"
    
    records = run_benchmark(llm, retriever, questions)
    export_and_report(records, run_version)


if __name__ == "__main__":
    main()
