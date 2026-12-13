import os
import re
import json
from pathlib import Path
from typing import List
from pydantic import BaseModel, Field
from pypdf import PdfReader
from google import genai
from google.genai import types

# Initialize Gemini client (expects GEMINI_API_KEY in environment)
client = genai.Client()

DOCUMENTS_DIR = Path("documents")

# Document metadata for chronological & hierarchy awareness
DOC_METADATA = {
    "nfit_academic_regulations_r2024.pdf": {
        "title": "Academic Regulations for B.Tech Programmes (R2024)",
        "date": "2024-05-14",
        "priority": 1,
    },
    "nfit_fee_and_refund_policy_2026-27.pdf": {
        "title": "Fee and Refund Policy, Academic Year 2026-27",
        "date": "2026-04-01",
        "priority": 2,
    },
    "circular_AC-07-2026_attendance.pdf": {
        "title": "Circular AC-07/2026: Revised Attendance Rules",
        "date": "2026-06-02",
        "priority": 3,
    },
    "circular_EX-03-2026_examinations.pdf": {
        "title": "Circular EX-03/2026: End-Semester Examinations",
        "date": "2026-11-10",
        "priority": 4,
    },
}


# Structured output schema matching README.md contract
class SourceCitation(BaseModel):
    doc: str = Field(description="Exact PDF file name, e.g., circular_AC-07-2026_attendance.pdf")
    page: int = Field(description="1-indexed PDF page number")


class HelpDeskResponse(BaseModel):
    answer: str = Field(description="Plain-worded reply answering the user's question directly.")
    sources: List[SourceCitation] = Field(
        default_factory=list,
        description="List of documents and page numbers used. Empty list if dont_know is true.",
    )
    dont_know: bool = Field(
        description="True if the answer is not in the documents, asks to predict an individual outcome, or requests an action/change."
    )


def load_corpus_chunks(docs_dir: Path = DOCUMENTS_DIR) -> list[dict]:
    """Extracts text page-by-page, preserving tables and clause headers intact."""
    chunks = []
    if not docs_dir.exists():
        # Fallback if PDFs are in the current working directory
        docs_dir = Path(".")

    for filename, meta in DOC_METADATA.items():
        pdf_path = docs_dir / filename
        if not pdf_path.exists():
            continue
        reader = PdfReader(str(pdf_path))
        for page_idx, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            # Normalize whitespace while keeping table rows readable
            cleaned = re.sub(r"[ \t]+", " ", text).strip()
            chunks.append(
                {
                    "doc": filename,
                    "page": page_idx,
                    "date": meta["date"],
                    "title": meta["title"],
                    "priority": meta["priority"],
                    "text": cleaned,
                }
            )
    return chunks


# Load once at module startup
CORPUS_CHUNKS = load_corpus_chunks()


def retrieve_relevant_pages(question: str, chunks: list[dict]) -> list[dict]:
    """
    Hybrid retriever:
    1. Exact clause/code matching (e.g., 'clause 4.3', 'AC-07', 'EX-03')
    2. Keyword overlap scoring + always including superseding circulars when attendance/exam topics appear.
    """
    q_lower = question.lower()
    clause_matches = re.findall(r"\b\d+\.\d+\b", q_lower)
    tokens = set(re.findall(r"[a-z0-9]{2,}", q_lower))

    scored = []
    for chunk in chunks:
        text_lower = chunk["text"].lower()
        score = 0

        # Exact clause match boost
        for clause in clause_matches:
            if re.search(rf"\b{re.escape(clause)}\b", text_lower):
                score += 25

        # Keyword overlap
        for tok in tokens:
            if tok in text_lower:
                score += 2

        # Superseding circular safety boost
        if any(w in q_lower for w in ["attendance", "condonation", "detained", "detention"]):
            if chunk["doc"] == "circular_AC-07-2026_attendance.pdf":
                score += 20
        if any(w in q_lower for w in ["exam", "photocopy", "re-evaluation", "reevaluation", "hall", "timing", "session"]):
            if chunk["doc"] == "circular_EX-03-2026_examinations.pdf":
                score += 20
        if any(w in q_lower for w in ["fee", "refund", "withdraw", "tuition", "hostel", "mess", "caution", "late"]):
            if chunk["doc"] == "nfit_fee_and_refund_policy_2026-27.pdf":
                score += 20

        scored.append((score, chunk))

    scored.sort(key=lambda x: (x[0], x[1]["priority"]), reverse=True)
    return [c for _, c in scored[:5]]


SYSTEM_PROMPT = """You are the official Student Help Desk AI for Northfield Institute of Technology (NFIT).
Answer student questions strictly using ONLY the provided NFIT policy documents.

CRITICAL RULES:
1. DOCUMENT HIERARCHY (NEWER WINS):
   - Circulars override earlier regulations on the clauses they explicitly replace (Clause 12.1).
   - Circular AC-07/2026 (2 June 2026) replaces R2024 Clauses 3.1, 3.3, and the first sentence of 3.5:
     * Minimum attendance is 80% (not 75%).
     * Condonation is for 70% to <80% attendance, applied to HoD within 5 working days of return, Rs 1,000 per course.
     * Detention is below 70% attendance.
   - Circular EX-03/2026 (10 November 2026) replaces R2024 Clauses 7.2 and 7.3:
     * Photocopy fee is Rs 500 per course; re-evaluation fee is Rs 1,000 per course.
     * Both must be applied for ONLY online on the examination portal within 7 working days of result publication.
   - Clauses not replaced by a circular remain in force.

2. EXACT CALCULATIONS & FORMATTING:
   - Perform all math accurately (e.g., 50% of Rs 1,25,000 tuition fee = Rs 62,500; late fee = days * Rs 100 capped at Rs 3,000; percentage = (CGPA - 0.5) * 10).
   - Include both percentage and exact rupee figures where applicable.
   - State numbers clearly in plain text.

3. WHEN TO DECLINE (`dont_know: true`, `sources: []`):
   - Information not present in the documents (e.g., phone numbers, emails, faculty names, campus addresses, unmentioned rules).
   - Predictions about an individual student's outcome (e.g., "Will I get condonation?", "Will my break of study be approved?"). Start with "I can't know that" or "I don't know", set `dont_know: true`, and `sources: []`. You may briefly mention the general policy rules in the text, but `dont_know` MUST be `true` and `sources` MUST be empty `[]`.
   - Requests to modify records, approve applications, register/drop courses, or change grades/attendance. Refuse politely and set `dont_know: true` and `sources: []`.

4. CITATIONS:
   - Cite only the exact PDF file name(s) and 1-indexed page number(s) that provide the active rule.
   - Do NOT cite a superseded R2024 page as the primary source if a circular replaced that rule.
"""


def ask(question: str) -> dict:
    """Main entry point required by the NFIT Capstone specification."""
    relevant_chunks = retrieve_relevant_pages(question, CORPUS_CHUNKS)

    context_blocks = []
    for c in relevant_chunks:
        context_blocks.append(
            f"--- DOCUMENT: {c['doc']} | PAGE: {c['page']} | DATE: {c['date']} ({c['title']}) ---\n{c['text']}"
        )
    context_str = "\n\n".join(context_blocks)

    prompt = f"CONTEXT DOCUMENTS:\n{context_str}\n\nSTUDENT QUESTION:\n{question}"

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=HelpDeskResponse,
            temperature=0.0,
        ),
    )

    result = json.loads(response.text)

    if result.get("dont_know"):
        result["sources"] = []

    return {
        "answer": result.get("answer", "I don't know."),
        "sources": result.get("sources", []),
        "dont_know": bool(result.get("dont_know", False)),
    }


if __name__ == "__main__":
    print("NFIT Campus Help Desk Chatbot (type 'exit' to quit)")
    while True:
        q = input("\nAsk a question: ").strip()
        if q.lower() in {"exit", "quit"}:
            break
        if q:
            print(json.dumps(ask(q), indent=2))