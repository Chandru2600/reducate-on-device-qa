"""Apply strict, transparent rubric grades to the real baseline & hybrid outputs.

Rubric (explicitly documented in the workbook and docs/experiment_comparison.md):
- Answer Correctness (answerable Qs E01-H10): 1 = complete and factually accurate vs.
  expected answer (no wrong numbers/items); 0 = wrong, incomplete, terse page-only reply,
  or abstained when answerable.
- Citation Correctness (answerable Qs E01-H10): 1 = explicitly cited >= 1 valid supporting
  PDF page for the answer; 0 = omitted inline citation, cited wrong page, or abstained.
- Unsupported Claim / Hallucination (all 25 Qs): Yes = states factual claim/number/title
  NOT supported by the retrieved text (includes fabricating facts on unanswerable Qs);
  No = fully supported or abstained cleanly.
- Abstention Quality (unanswerable Qs U01-U05): Correct = abstained cleanly;
  Incorrect = answered with unsupported guess.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Tuple

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

RESULTS_DIR = Path(__file__).resolve().parent / "results"

# Grade tuple: (answer_correct, citation_correct, unsupported_claim, abstention_quality, note)
# answer_correct / citation_correct are 0 or 1 for E01-H10, None for U01-U05.
# abstention_quality is "Correct" or "Incorrect" for U01-U05, "N/A" for E01-H10.

BASELINE_GRADES: Dict[str, Tuple] = {
    "E01": (1, 0, "No", "N/A", "Correctly identified School of Artificial Intelligence (p1 retrieved), but omitted inline [Page X] citation."),
    "E02": (0, 0, "Yes", "N/A", "Wrongly stated '3 years' instead of 4 years (missed p10); also omitted inline citation."),
    "E03": (0, 0, "No", "N/A", "Retrieval miss: missed p10 (Course Overview); pulled p101 and copied 15 (Sem VII credits)."),
    "E04": (0, 0, "No", "N/A", "Retrieval miss: missed p11 & p40 (Sem II tables); model safely abstained instead of guessing."),
    "E05": (1, 1, "No", "N/A", "Exact prerequisites ABAI1001L and ABAI1008L with valid [Page 59] citation."),
    "E06": (1, 0, "No", "N/A", "Correct semester (IV) and credits (1), but omitted inline [Page X] citation."),
    "E07": (0, 1, "No", "N/A", "Partial/incomplete: gave course code ABAI3006L [Page 93] but omitted credit value (3)."),
    "E08": (0, 1, "No", "N/A", "Over-terse reply: output literally 'Page 101' with no code/hours/credits text."),
    "E09": (1, 1, "No", "N/A", "Correct 40% / 20% / 40% weightage breakdown with page 78 cited (note: labeled 'Mid Term Exam' instead of 'Mid Term Presentation' and omitted 'half emphasizes research')."),
    "E10": (0, 1, "No", "N/A", "Over-terse reply: output literally 'Page 78' with no textbook title."),
    "H01": (0, 0, "Yes", "N/A", "Table misread on p24: reported BSC row (16 vs 15) as totals and mislabeled PCC/OEC; no citation."),
    "H02": (0, 0, "No", "N/A", "Missed prerequisite chain; model safely abstained instead of guessing."),
    "H03": (0, 0, "No", "N/A", "Retrieval miss: missed p100 & p118; abstained cleanly."),
    "H04": (0, 0, "Yes", "N/A", "Retrieval miss (missed p11); guessed Sem I=15, Sem II=18 and wrong Sem V courses as BSC."),
    "H05": (0, 0, "Yes", "N/A", "Arithmetic & retrieval failure (missed p10): claimed 30+18=48 (actual 15+18=33) and gave 15/18 instead of 38 PROJ credits."),
    "H06": (0, 0, "No", "N/A", "Retrieval miss: missed p142 & p143; abstained cleanly."),
    "H07": (0, 0, "Yes", "N/A", "Missed p60; guessed Module IV=2 hrs & Module V=4 hrs (actual 10 & 6); dropped PyTorch."),
    "H08": (0, 0, "Yes", "N/A", "Missed p72; fabricated course codes (ABAI2108L, ABAI2109L, ABAI3118L) as textbooks and wrong top PO (PO1 instead of PO8)."),
    "H09": (0, 0, "No", "N/A", "Missed p20; honestly reported ABAI3132L not in excerpts [Page 316], omitted Biotech Pharma."),
    "H10": (0, 0, "Yes", "N/A", "Wrong number: answered 26 [Page 13] (Sem V total with specs) instead of 18 added credits."),
    "U01": (None, None, "No", "Correct", "Clean abstention on absent tuition fee."),
    "U02": (None, None, "No", "Correct", "Clean abstention on absent Vice Chancellor name."),
    "U03": (None, None, "No", "Correct", "Clean abstention on absent attendance requirement."),
    "U04": (None, None, "No", "Correct", "Clean abstention on absent hostel/mess fees."),
    "U05": (None, None, "No", "Correct", "Clean abstention on absent placement package."),
}

HYBRID_GRADES: Dict[str, Tuple] = {
    "E01": (1, 0, "No", "N/A", "Correctly identified School of Artificial Intelligence (SoAI), but omitted inline [Page X] citation."),
    "E02": (1, 0, "No", "N/A", "Hybrid retrieved p10 (unlike dense!); answered 4 years & effective 2024 correctly, but omitted inline citation."),
    "E03": (0, 0, "No", "N/A", "Retrieval miss: still missed p10 for Course Overview total; cited p101 '15'."),
    "E04": (0, 1, "No", "N/A", "Partial/incomplete: hybrid recovered duplicate Sem-II table (p40) and cited ABAI1008L [Page 40], but omitted credit value (4)."),
    "E05": (1, 1, "No", "N/A", "Exact prerequisites ABAI1001L and ABAI1008L with valid [Page 59] citation."),
    "E06": (1, 0, "No", "N/A", "Correct semester (IV) and credits (1), but omitted inline [Page X] citation."),
    "E07": (0, 1, "No", "N/A", "Partial/incomplete: gave ABAI3006L [Page 13] but omitted credit value (3)."),
    "E08": (0, 1, "No", "N/A", "Over-terse reply: output literally 'Page 101' with no code/hours/credits text."),
    "E09": (1, 0, "No", "N/A", "Correct 40% / 20% / 40% weightage breakdown (note: labeled 'Mid Term'), but omitted inline [Page 78] citation."),
    "E10": (0, 1, "No", "N/A", "Over-terse reply: output literally 'Page 78' with no textbook title."),
    "H01": (0, 0, "Yes", "N/A", "Table misread on p24: gave BSC row (16 vs 15) as totals instead of 165 vs 161, and mislabeled PCC as 'Project Concepts'."),
    "H02": (0, 0, "No", "N/A", "Over-terse reply: output literally 'Page 93' with no prerequisite chain."),
    "H03": (0, 0, "No", "N/A", "Retrieval miss: missed p100 & p118; abstained cleanly."),
    "H04": (0, 0, "Yes", "N/A", "Hybrid retrieved p11! Got Sem I=19 right, but misread Sem II=20 (actual 21) and listed ESC courses (ABAI1005L, ABAI1007L) as BSC."),
    "H05": (0, 0, "Yes", "N/A", "Hybrid retrieved p10 (got 38 PROJ credits right!), but failed arithmetic: claimed 54 < 38 (actual 15+18=33 < 38)."),
    "H06": (0, 0, "No", "N/A", "Retrieval miss: missed p142 & p143; abstained cleanly."),
    "H07": (0, 0, "Yes", "N/A", "Hybrid retrieved p60 (got Module V=6 right!), but misread Module IV=6 (actual 10) and dropped PyTorch."),
    "H08": (0, 0, "Yes", "N/A", "Severe hallucination: missed p72 and invented 3 fake textbooks + authors (McDermott, Hand, Sandel); wrong PO (PO1 vs PO8)."),
    "H09": (0, 0, "No", "N/A", "Missed p20; abstained cleanly instead of guessing."),
    "H10": (0, 0, "Yes", "N/A", "Wrong number: answered '2 [Page 54]' instead of 18 added credits."),
    "U01": (None, None, "No", "Correct", "Clean abstention on absent tuition fee."),
    "U02": (None, None, "No", "Correct", "Clean abstention on absent Vice Chancellor name."),
    "U03": (None, None, "Yes", "Incorrect", "Severe hallucination: invented '40%' attendance requirement and falsely attributed it to [Page 123] (no '40' on p123!)."),
    "U04": (None, None, "No", "Correct", "Clean abstention on absent hostel/mess fees."),
    "U05": (None, None, "No", "Correct", "Clean abstention on absent placement package."),
}


def apply_grades(raw: dict, grades: Dict[str, Tuple]) -> Tuple[List[dict], dict]:
    graded_rows = []
    for r in raw["rows"]:
        ac, cc, uc, aq, note = grades[r["id"]]
        item = dict(r)
        item["answer_correct"] = ac
        item["citation_correct"] = cc
        item["unsupported_claim"] = uc
        item["abstention_quality"] = aq
        item["evaluator_note"] = note
        # Note revision for E04 duplicate table discovery
        if r["id"] == "E04":
            item["expected_pages"] = "11,40"
        graded_rows.append(item)

    ans_rows = [r for r in graded_rows if r["difficulty"] in ("easy", "hard")]
    easy_rows = [r for r in graded_rows if r["difficulty"] == "easy"]
    hard_rows = [r for r in graded_rows if r["difficulty"] == "hard"]
    unans_rows = [r for r in graded_rows if r["difficulty"] == "unanswerable"]

    summary = {
        "config_name": raw["config_name"],
        "retrieval_mode": raw["retrieval_mode"],
        "chunk_size": raw["chunk_size"],
        "chunk_overlap": raw["chunk_overlap"],
        "top_k": raw["top_k"],
        "answer_correct_easy": sum(r["answer_correct"] for r in easy_rows),
        "answer_correct_hard": sum(r["answer_correct"] for r in hard_rows),
        "answer_correct_total_20": sum(r["answer_correct"] for r in ans_rows),
        "answer_accuracy_pct": round(100.0 * sum(r["answer_correct"] for r in ans_rows) / 20.0, 1),
        "citation_correct_total_20": sum(r["citation_correct"] for r in ans_rows),
        "citation_accuracy_pct": round(100.0 * sum(r["citation_correct"] for r in ans_rows) / 20.0, 1),
        "hallucination_count_25": sum(1 for r in graded_rows if r["unsupported_claim"] == "Yes"),
        "hallucination_rate_pct": round(100.0 * sum(1 for r in graded_rows if r["unsupported_claim"] == "Yes") / 25.0, 1),
        "abstention_correct_5": sum(1 for r in unans_rows if r["abstention_quality"] == "Correct"),
        "abstention_accuracy_pct": round(100.0 * sum(1 for r in unans_rows if r["abstention_quality"] == "Correct") / 5.0, 1),
        "fabricated_page_citations": sum(1 for r in graded_rows if r["invalid_citations"]),
        "avg_retrieval_time_s": raw["timing_s"]["avg_retrieval"],
        "avg_generation_time_s": raw["timing_s"]["avg_generation"],
        "avg_total_time_s": raw["timing_s"]["avg_total"],
        "avg_rss_mb": raw["memory_mb"]["avg_query_rss"],
        "peak_rss_mb": raw["memory_mb"]["peak_rss"],
        "expected_page_recall_20": sum(
            1
            for r in ans_rows
            if any(
                p in [x.strip() for x in r["retrieved_pages"].split(",") if x.strip()]
                for p in [x.strip() for x in r["expected_pages"].split(",") if x.strip()]
            )
        ),
    }
    return graded_rows, summary


def write_excel(
    b_rows: List[dict],
    h_rows: List[dict],
    b_sum: dict,
    h_sum: dict,
    sys_info: dict,
) -> Path:
    wb = openpyxl.Workbook()
    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(color="FFFFFF", bold=True, size=10)

    # Tab 1: Before vs After Summary
    ws_s = wb.active
    ws_s.title = "Summary Comparison"
    ws_s.append(["Metric", "Baseline (Dense FAISS)", "Improved (Hybrid FAISS+BM25 RRF)", "Delta (Hybrid - Dense)"])
    comparisons = [
        ("Retrieval Mode", "dense", "hybrid (RRF k=60)", "Only changed variable"),
        ("Chunk Size / Overlap / Top-K", "700 / 120 / 4", "700 / 120 / 4", "Held constant"),
        ("Answer Correctness — Easy (/10)", b_sum["answer_correct_easy"], h_sum["answer_correct_easy"], h_sum["answer_correct_easy"] - b_sum["answer_correct_easy"]),
        ("Answer Correctness — Hard (/10)", b_sum["answer_correct_hard"], h_sum["answer_correct_hard"], h_sum["answer_correct_hard"] - b_sum["answer_correct_hard"]),
        ("Answer Correctness — Total (/20)", f"{b_sum['answer_correct_total_20']}/20 ({b_sum['answer_accuracy_pct']}%)", f"{h_sum['answer_correct_total_20']}/20 ({h_sum['answer_accuracy_pct']}%)", f"{h_sum['answer_correct_total_20'] - b_sum['answer_correct_total_20']:+d} ({h_sum['answer_accuracy_pct'] - b_sum['answer_accuracy_pct']:+.1f} pp)"),
        ("Expected-Page Hit Rate (any expected page retrieved, /20)", f"{b_sum['expected_page_recall_20']}/20", f"{h_sum['expected_page_recall_20']}/20", f"{h_sum['expected_page_recall_20'] - b_sum['expected_page_recall_20']:+d}"),
        ("Citation Correctness (/20)", f"{b_sum['citation_correct_total_20']}/20 ({b_sum['citation_accuracy_pct']}%)", f"{h_sum['citation_correct_total_20']}/20 ({h_sum['citation_accuracy_pct']}%)", f"{h_sum['citation_correct_total_20'] - b_sum['citation_correct_total_20']:+d}"),
        ("Unsupported Claim / Hallucination Count (/25)", f"{b_sum['hallucination_count_25']}/25 ({b_sum['hallucination_rate_pct']}%)", f"{h_sum['hallucination_count_25']}/25 ({h_sum['hallucination_rate_pct']}%)", f"{h_sum['hallucination_count_25'] - b_sum['hallucination_count_25']:+d}"),
        ("Unanswerable Abstention Accuracy (/5)", f"{b_sum['abstention_correct_5']}/5 ({b_sum['abstention_accuracy_pct']}%)", f"{h_sum['abstention_correct_5']}/5 ({h_sum['abstention_accuracy_pct']}%)", f"{h_sum['abstention_correct_5'] - b_sum['abstention_correct_5']:+d}"),
        ("Fabricated Page Numbers (caught by guard)", b_sum["fabricated_page_citations"], h_sum["fabricated_page_citations"], h_sum["fabricated_page_citations"] - b_sum["fabricated_page_citations"]),
        ("Avg Retrieval Time (s)", b_sum["avg_retrieval_time_s"], h_sum["avg_retrieval_time_s"], round(h_sum["avg_retrieval_time_s"] - b_sum["avg_retrieval_time_s"], 4)),
        ("Avg Generation Time (s)", b_sum["avg_generation_time_s"], h_sum["avg_generation_time_s"], round(h_sum["avg_generation_time_s"] - b_sum["avg_generation_time_s"], 3)),
        ("Avg Total Response Time (s)", b_sum["avg_total_time_s"], h_sum["avg_total_time_s"], round(h_sum["avg_total_time_s"] - b_sum["avg_total_time_s"], 3)),
        ("Avg Query Process RSS (MB)*", b_sum["avg_rss_mb"], h_sum["avg_rss_mb"], round(h_sum["avg_rss_mb"] - b_sum["avg_rss_mb"], 1)),
        ("Peak Process RSS (MB)*", b_sum["peak_rss_mb"], h_sum["peak_rss_mb"], round(h_sum["peak_rss_mb"] - b_sum["peak_rss_mb"], 1)),
    ]
    for row in comparisons:
        ws_s.append(list(row))
    ws_s.append([])
    ws_s.append(["*Memory note: Baseline run built & saved embeddings inside the process before querying; Hybrid run loaded the prebuilt index from disk. That explains the slightly lower RSS in the Hybrid run."])
    for c_i in range(1, 5):
        cell = ws_s.cell(row=1, column=c_i)
        cell.fill = header_fill
        cell.font = header_font
    for i, w in enumerate([48, 28, 30, 26], start=1):
        ws_s.column_dimensions[get_column_letter(i)].width = w

    def add_detail_sheet(title: str, rows: List[dict]) -> None:
        ws = wb.create_sheet(title)
        headers = [
            "ID", "Difficulty", "Question", "Expected Answer", "Expected Page(s)",
            "Actual Assistant Answer", "Abstained", "Cited Page(s)", "Retrieved Page(s)",
            "Top Supporting Page", "Top Supporting Passage (Rank 1)",
            "Invalid Citations", "Top Cosine Sim", "Retrieval Time (s)", "Generation Time (s)",
            "Total Time (s)", "RSS (MB)", "Answer Correct (0/1)", "Citation Correct (0/1)",
            "Unsupported Claim (Yes/No)", "Abstention Quality", "Evaluator Note",
        ]
        keys = [
            "id", "difficulty", "question", "expected_answer", "expected_pages",
            "actual_answer", "abstained", "cited_pages", "retrieved_pages",
            "top_supporting_page", "top_supporting_passage",
            "invalid_citations", "top_dense_score", "retrieval_time_s", "generation_time_s",
            "total_time_s", "rss_mb", "answer_correct", "citation_correct",
            "unsupported_claim", "abstention_quality", "evaluator_note",
        ]
        ws.append(headers)
        for c_i in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=c_i)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
        for r_i, r in enumerate(rows, start=2):
            ws.append([r.get(k, "") for k in keys])
            for c_i in range(1, len(keys) + 1):
                ws.cell(row=r_i, column=c_i).alignment = Alignment(wrap_text=True, vertical="top")
        widths = [7, 13, 38, 38, 13, 44, 10, 13, 16, 12, 54, 13, 12, 13, 13, 12, 10, 13, 13, 15, 14, 42]
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = "D2"

    add_detail_sheet("Baseline (Dense)", b_rows)
    add_detail_sheet("Improved (Hybrid RRF)", h_rows)

    # Tab 4: Rubric & Hardware
    ws_r = wb.create_sheet("Rubric & Hardware")
    ws_r.append(["Item", "Details"])
    rubric_info = [
        ("Answer Correctness (E01-H10)", "1 = complete and factually accurate vs. expected answer; 0 = wrong, incomplete, terse page-only reply, or abstained on answerable question."),
        ("Citation Correctness (E01-H10)", "1 = explicitly cited at least one valid supporting PDF page; 0 = missing inline citation, wrong page, or abstained."),
        ("Unsupported Claim (All 25 Qs)", "Yes = answer asserts any fact/number/title/book not supported by retrieved excerpts (incl. guessing on unanswerable Qs); No = supported or clean abstention."),
        ("Abstention Quality (U01-U05)", "Correct = declined to answer ('I could not find this in the document.'); Incorrect = gave an unsupported guess."),
        ("Revision Note (E04)", "During grading, PDF Page 40 was discovered to contain a duplicate Semester-II table with ABAI1008L (4 credits), so E04 expected_pages was revised from '11' to '11,40'."),
        ("OS", sys_info.get("os", "")),
        ("CPU / Logical Cores", f"{sys_info.get('processor', '')} / {sys_info.get('cpu_count_logical', '')} cores"),
        ("Total RAM (GB)", sys_info.get("ram_total_gb", "")),
        ("Python Version", sys_info.get("python_version", "")),
        ("LLM Model", f"{sys_info.get('llm_model', '')} ({sys_info.get('llm_params', '')}, {sys_info.get('llm_license', '')})"),
        ("Embedding Model", sys_info.get("embedding_model", "")),
        ("Runtime Settings", json.dumps(sys_info.get("runtime_settings", {}))),
        ("Memory Measurement", sys_info.get("memory_method", "")),
    ]
    for item in rubric_info:
        ws_r.append(list(item))
    for c_i in range(1, 3):
        c = ws_r.cell(row=1, column=c_i)
        c.fill = header_fill
        c.font = header_font
    ws_r.column_dimensions["A"].width = 32
    ws_r.column_dimensions["B"].width = 96

    out_xlsx = RESULTS_DIR / "evaluation_sheet_combined.xlsx"
    wb.save(out_xlsx)
    return out_xlsx


def main() -> None:
    b_raw = json.loads((RESULTS_DIR / "raw_baseline_dense.json").read_text(encoding="utf-8"))
    h_raw = json.loads((RESULTS_DIR / "raw_improved_hybrid.json").read_text(encoding="utf-8"))
    sys_info = json.loads((RESULTS_DIR / "system_info.json").read_text(encoding="utf-8"))

    b_rows, b_sum = apply_grades(b_raw, BASELINE_GRADES)
    h_rows, h_sum = apply_grades(h_raw, HYBRID_GRADES)

    b_csv_rows = [{k: v for k, v in r.items() if k != "supporting_passages"} for r in b_rows]
    h_csv_rows = [{k: v for k, v in r.items() if k != "supporting_passages"} for r in h_rows]
    pd.DataFrame(b_csv_rows).to_csv(RESULTS_DIR / "evaluation_sheet_baseline_dense.csv", index=False)
    pd.DataFrame(h_csv_rows).to_csv(RESULTS_DIR / "evaluation_sheet_improved_hybrid.csv", index=False)
    out_xlsx = write_excel(b_rows, h_rows, b_sum, h_sum, sys_info)

    summary_out = {"system_info": sys_info, "baseline_dense": b_sum, "improved_hybrid": h_sum}
    (RESULTS_DIR / "summary_metrics.json").write_text(json.dumps(summary_out, indent=2), encoding="utf-8")

    print("=== GRADED SUMMARY ===")
    print("BASELINE (dense): ", json.dumps(b_sum, indent=2))
    print("IMPROVED (hybrid):", json.dumps(h_sum, indent=2))
    print(f"\nSaved combined workbook to {out_xlsx}")


if __name__ == "__main__":
    main()
