"""RAG pipeline for the NFIT Campus Help Desk AI."""

from __future__ import annotations

import json
import math
import os
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, List, Optional

from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from dotenv import load_dotenv

load_dotenv(override=True)
ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)

_CLIENT = None

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCUMENTS_DIR = PROJECT_ROOT / "documents"

# Known document ordering metadata (chronological priority: higher overrides lower on replaced clauses)
DOC_METADATA: dict[str, dict[str, Any]] = {
    "nfit_academic_regulations_r2024.pdf": {
        "title": "Academic Regulations for B.Tech Programmes (R2024)",
        "date": "2024-05-14",
        "priority": 1,
        "doc_type": "regulation",
    },
    "nfit_fee_and_refund_policy_2026-27.pdf": {
        "title": "Fee and Refund Policy, Academic Year 2026-27",
        "date": "2026-04-01",
        "priority": 2,
        "doc_type": "policy",
    },
    "circular_AC-07-2026_attendance.pdf": {
        "title": "Circular AC-07/2026: Revised Attendance Rules",
        "date": "2026-06-02",
        "priority": 3,
        "doc_type": "circular",
    },
    "circular_EX-03-2026_examinations.pdf": {
        "title": "Circular EX-03/2026: End-Semester Examinations",
        "date": "2026-11-10",
        "priority": 4,
        "doc_type": "circular",
    },
}

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "can", "shall", "to", "of", "in", "for",
    "on", "with", "at", "by", "from", "as", "into", "about", "like",
    "through", "after", "over", "between", "out", "against", "during",
    "without", "before", "under", "around", "among", "and", "but", "or",
    "nor", "so", "yet", "if", "then", "than", "that", "this", "these",
    "those", "what", "which", "who", "whom", "whose", "where", "when",
    "why", "how", "i", "my", "me", "we", "our", "you", "your", "he",
    "she", "it", "its", "they", "their", "them", "am", "get", "much",
    "many", "any", "all", "each", "every", "some", "no", "not", "only",
    "say", "says", "said", "tell",
}

ORDINAL_WORDS = {
    "first": "1",
    "second": "2",
    "third": "3",
    "fourth": "4",
    "fifth": "5",
    "sixth": "6",
    "seventh": "7",
    "eighth": "8",
    "ninth": "9",
    "tenth": "10",
}

DOMAIN_SYNONYMS = {
    "exam": ["examination", "examinations", "ese"],
    "exams": ["examination", "examinations", "ese"],
    "examination": ["exam", "exams", "ese"],
    "examinations": ["exam", "exams", "ese"],
    "reevaluation": ["re-evaluation", "revaluation"],
    "re-evaluation": ["reevaluation", "revaluation"],
    "withdraw": ["withdrawal", "withdrawn"],
    "withdrawal": ["withdraw", "withdrawn"],
    "fee": ["fees", "charge", "charges"],
    "fees": ["fee", "charge", "charges"],
    "timing": ["timings", "time", "schedule", "session"],
    "timings": ["timing", "time", "schedule", "session"],
    "percent": ["percentage"],
    "percentage": ["percent"],
    "mark": ["marks"],
    "marks": ["mark"],
    "credit": ["credits"],
    "credits": ["credit"],
    "rule": ["rules", "clause", "clauses", "regulation", "regulations"],
    "rules": ["rule", "clause", "clauses", "regulation", "regulations"],
}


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
        description=(
            "True if the answer is not in the documents, asks to predict an individual "
            "outcome, or requests an administrative action or record modification."
        )
    )


@dataclass
class DocumentChunk:
    chunk_id: str
    doc: str
    page: int
    title: str
    date: str
    priority: int
    doc_type: str
    section: str
    clause_id: Optional[str]
    text: str
    supersession: str = "none"  # "none", "partial", "full"
    superseded_by: list[dict[str, Any]] = field(default_factory=list)
    active_text: str = ""

    def __post_init__(self) -> None:
        if not self.active_text:
            self.active_text = self.text


@dataclass
class CorpusIndex:
    chunks: list[DocumentChunk]
    doc_page_counts: dict[str, int]
    known_clauses: set[str]
    doc_codes: dict[str, str]
    tfidf_vectorizer: TfidfVectorizer
    tfidf_matrix: Any
    bm25_doc_freqs: dict[str, int]
    bm25_chunk_tfs: list[Counter]
    bm25_avg_len: float


def load_env_file(env_path: Optional[Path] = None) -> None:
    """Load environment variables from .env without overriding existing process env vars."""
    target = env_path or (PROJECT_ROOT / ".env")
    if not target.exists():
        return

    try:
        from dotenv import load_dotenv  # type: ignore

        load_dotenv(dotenv_path=target, override=False)
        return
    except ImportError:
        pass

    for raw_line in target.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        if key:
            os.environ.setdefault(key, value)


load_env_file()


def _strip_running_footer_or_header(line: str) -> bool:
    """Return True if line is the synthetic running header/footer disclaimer."""
    return bool(
        re.search(
            r"Northfield Institute of Technology is a fictional institute made for this course",
            line,
            re.IGNORECASE,
        )
    )


def _split_table_cells(line: str) -> list[str]:
    """Split a layout-extracted line into columns if separated by 3+ spaces."""
    stripped = line.strip()
    if not stripped:
        return []
    return [cell.strip() for cell in re.split(r"\s{3,}", stripped) if cell.strip()]


def format_layout_page_text(raw_layout: str) -> str:
    """Clean layout-extracted PDF page text and convert aligned tables to Markdown tables."""
    lines = raw_layout.splitlines()
    cleaned_lines: list[str] = []
    i = 0

    while i < len(lines):
        raw = lines[i]
        if _strip_running_footer_or_header(raw):
            i += 1
            continue

        cells = _split_table_cells(raw)
        # Detect contiguous table blocks: 2+ consecutive lines with 2+ column cells
        if len(cells) >= 2:
            table_rows: list[list[str]] = [cells]
            j = i + 1
            while j < len(lines):
                next_raw = lines[j]
                if _strip_running_footer_or_header(next_raw):
                    j += 1
                    continue
                next_cells = _split_table_cells(next_raw)
                if len(next_cells) >= 2:
                    table_rows.append(next_cells)
                    j += 1
                else:
                    break

            if len(table_rows) >= 2:
                max_cols = max(len(r) for r in table_rows)
                padded = [r + [""] * (max_cols - len(r)) for r in table_rows]
                header = "| " + " | ".join(padded[0]) + " |"
                sep = "| " + " | ".join("---" for _ in range(max_cols)) + " |"
                cleaned_lines.append(header)
                cleaned_lines.append(sep)
                for row in padded[1:]:
                    cleaned_lines.append("| " + " | ".join(row) + " |")
                i = j
                continue

        stripped = re.sub(r"\s+", " ", raw).strip()
        if stripped:
            # Join wrapped continuation lines onto previous paragraph/clause line
            is_indented_cont = bool(re.match(r"^\s{6,}\S", raw))
            is_new_heading_or_clause = bool(
                re.match(r"^(?:\d+\.\d+|\d+\.|[A-Z][a-z]+:|\|)", stripped)
            )
            if (
                is_indented_cont
                and not is_new_heading_or_clause
                and cleaned_lines
                and not cleaned_lines[-1].startswith("|")
            ):
                cleaned_lines[-1] = f"{cleaned_lines[-1]} {stripped}"
            else:
                cleaned_lines.append(stripped)
        elif cleaned_lines and cleaned_lines[-1] != "":
            cleaned_lines.append("")

        i += 1

    # Collapse multiple blank lines
    text = "\n".join(cleaned_lines)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text


def extract_pdf_pages(docs_dir: Optional[Path] = None) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Extract 1-indexed pages from all PDFs in documents/ or data/ while preserving tables."""
    if docs_dir is None:
        if DOCUMENTS_DIR.exists() and any(DOCUMENTS_DIR.glob("*.pdf")):
            docs_dir = DOCUMENTS_DIR
        elif (PROJECT_ROOT / "data").exists() and any((PROJECT_ROOT / "data").glob("*.pdf")):
            docs_dir = PROJECT_ROOT / "data"
        else:
            docs_dir = PROJECT_ROOT
    elif not docs_dir.exists():
        docs_dir = PROJECT_ROOT / "data" if (PROJECT_ROOT / "data").exists() else PROJECT_ROOT

    known_files = list(DOC_METADATA.keys())
    discovered = sorted(p.name for p in docs_dir.glob("*.pdf") if p.name not in DOC_METADATA)
    ordered_files = known_files + discovered

    pages: list[dict[str, Any]] = []
    doc_page_counts: dict[str, int] = {}

    for idx, filename in enumerate(ordered_files, start=1):
        pdf_path = docs_dir / filename
        if not pdf_path.exists():
            continue

        meta = DOC_METADATA.get(
            filename,
            {
                "title": filename,
                "date": "",
                "priority": idx,
                "doc_type": "circular" if "circular" in filename.lower() else "policy",
            },
        )
        reader = PdfReader(str(pdf_path))
        doc_page_counts[filename] = len(reader.pages)

        for page_idx, page in enumerate(reader.pages, start=1):
            layout_text = page.extract_text(extraction_mode="layout") or ""
            formatted = format_layout_page_text(layout_text)
            if not formatted:
                fallback = page.extract_text() or ""
                formatted = re.sub(r"[ \t]+", " ", fallback).strip()

            pages.append(
                {
                    "doc": filename,
                    "page": page_idx,
                    "title": meta["title"],
                    "date": meta["date"],
                    "priority": meta["priority"],
                    "doc_type": meta["doc_type"],
                    "text": formatted,
                }
            )

    return pages, doc_page_counts


def _split_page_into_chunks(
    page_info: dict[str, Any],
    doc_state: dict[str, str],
) -> list[DocumentChunk]:
    """Split a page into section/clause chunks while preserving tables and headers."""
    doc = page_info["doc"]
    page_num = page_info["page"]
    doc_type = page_info["doc_type"]
    lines = page_info["text"].splitlines()

    chunks: list[DocumentChunk] = []
    current_section = doc_state.get("section", page_info["title"])
    preamble_lines: list[str] = []

    current_clause_id: Optional[str] = None
    current_lines: list[str] = []
    in_section_block = False

    def flush_chunk() -> None:
        nonlocal current_clause_id, current_lines
        body = "\n".join(line for line in current_lines if line is not None).strip()
        if not body:
            current_clause_id = None
            current_lines = []
            return
        # Skip bare section-heading-only or signature-only chunks with no substantive rule text
        non_empty = [l.strip() for l in body.splitlines() if l.strip()]
        if len(non_empty) == 1 and (
            re.match(r"^\d+\.\s+.{1,60}$", non_empty[0])
            or non_empty[0].lower() in {"northfield institute of technology"}
        ):
            current_clause_id = None
            current_lines = []
            return

        chunk_id = f"{doc}:p{page_num}:{current_clause_id or f'sec_{len(chunks)+1}'}"
        prefix = f"[{page_info['title']} | Section: {current_section}]"
        if doc_type == "circular" and preamble_lines:
            header_ctx = " ".join(preamble_lines)
            full_text = f"{prefix}\n{header_ctx}\n{body}"
        else:
            full_text = f"{prefix}\n{body}"

        chunks.append(
            DocumentChunk(
                chunk_id=chunk_id,
                doc=doc,
                page=page_num,
                title=page_info["title"],
                date=page_info["date"],
                priority=page_info["priority"],
                doc_type=doc_type,
                section=current_section,
                clause_id=current_clause_id,
                text=full_text,
            )
        )
        current_clause_id = None
        current_lines = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current_lines:
                current_lines.append("")
            continue

        # Sub-clause like "4.3 To pass..." or "2.1 Fees..."
        sub_match = re.match(r"^(\d+\.\d+)\s+(.+)$", stripped)
        # Major section heading like "3. Attendance" or circular numbered item "1. Minimum attendance..."
        sec_match = re.match(r"^(\d+)\.\s+(.+)$", stripped)

        if sub_match:
            # Flush any prior sub-clause or preamble/section intro if we are entering a new sub-clause
            if current_lines and (current_clause_id is not None or not in_section_block):
                flush_chunk()
            elif current_lines and in_section_block:
                # Section intro had a table or paragraph (e.g. Fee section 3 table before 3.1) -> keep together!
                pass

            if current_clause_id is None and current_lines:
                # Flush section table/intro separately ONLY if there's no table, else keep 3.1..3.3 attached to section 3
                has_table = any(l.startswith("|") for l in current_lines)
                if not has_table:
                    flush_chunk()
                    current_clause_id = sub_match.group(1)
                    current_lines = [stripped]
                else:
                    current_lines.append(stripped)
            else:
                current_clause_id = sub_match.group(1)
                current_lines = [stripped]
            in_section_block = False
            continue

        if sec_match:
            item_num = sec_match.group(1)
            item_rest = sec_match.group(2)

            # In circulars, "1. ...", "2. ..." are individual numbered rules
            if doc_type == "circular":
                if current_lines:
                    flush_chunk()
                current_clause_id = f"item-{item_num}"
                current_lines = [stripped]
                in_section_block = False
            else:
                if current_lines:
                    flush_chunk()
                current_section = stripped
                doc_state["section"] = current_section
                current_clause_id = item_num
                current_lines = [stripped]
                in_section_block = True
            continue

        # Closing note in circular like "Clauses 3.2, 3.4 and 3.6 of R2024 are not changed..."
        if doc_type == "circular" and re.match(
            r"^(?:Clauses?|Dean|Controller)\b", stripped, re.IGNORECASE
        ):
            if current_lines:
                flush_chunk()
            if stripped.lower().startswith("clauses"):
                chunks.append(
                    DocumentChunk(
                        chunk_id=f"{doc}:p{page_num}:note_{len(chunks)+1}",
                        doc=doc,
                        page=page_num,
                        title=page_info["title"],
                        date=page_info["date"],
                        priority=page_info["priority"],
                        doc_type=doc_type,
                        section=current_section,
                        clause_id=None,
                        text=f"[{page_info['title']}]\n{stripped}",
                    )
                )
            continue

        if not current_lines and not chunks and doc_type == "circular":
            preamble_lines.append(stripped)
        elif not current_lines and current_clause_id is None:
            current_lines.append(stripped)
        else:
            current_lines.append(stripped)

    if current_lines:
        flush_chunk()

    # Fallback: if a page had only preamble lines, emit one page chunk
    if not chunks and page_info["text"].strip():
        chunks.append(
            DocumentChunk(
                chunk_id=f"{doc}:p{page_num}:full",
                doc=doc,
                page=page_num,
                title=page_info["title"],
                date=page_info["date"],
                priority=page_info["priority"],
                doc_type=doc_type,
                section=current_section,
                clause_id=None,
                text=f"[{page_info['title']}]\n{page_info['text']}",
            )
        )

    return chunks


def _resolve_target_docs(chunk_text: str, all_chunks: list[DocumentChunk], source_priority: int) -> set[str]:
    """Identify which older document(s) a circular's replacement directive targets."""
    text_lower = chunk_text.lower()
    older_docs = {c.doc for c in all_chunks if c.priority < source_priority}
    matched: set[str] = set()

    for doc in older_docs:
        if "r2024" in text_lower and "r2024" in doc.lower():
            matched.add(doc)
        elif "fee and refund policy" in text_lower and "fee_and_refund" in doc.lower():
            matched.add(doc)

    if not matched and "academic regulations" in text_lower:
        matched.update(c.doc for c in all_chunks if c.doc_type == "regulation" and c.priority < source_priority)

    return matched


def apply_supersession_rules(chunks: list[DocumentChunk]) -> None:
    """
    Dynamically inspect circular chunks for explicit clause replacement directives
    and mark ONLY those explicitly replaced clauses in the targeted older document as
    superseded (full or first-sentence partial), leaving all other clauses active.
    """
    replacement_pattern = re.compile(
        r"replaces\s+(the\s+first\s+sentence\s+of\s+)?clauses?\s+"
        r"(\d+\.\d+(?:\s*(?:,|and)\s*\d+\.\d+)*)",
        re.IGNORECASE,
    )

    doc_full_text: dict[str, str] = {}
    for c in chunks:
        doc_full_text[c.doc] = doc_full_text.get(c.doc, "") + "\n" + c.text

    directives: list[dict[str, Any]] = []
    for chunk in chunks:
        if chunk.doc_type != "circular":
            continue
        target_docs = _resolve_target_docs(chunk.text, chunks, chunk.priority)
        if not target_docs:
            target_docs = _resolve_target_docs(doc_full_text.get(chunk.doc, ""), chunks, chunk.priority)
        if not target_docs:
            continue
        for match in replacement_pattern.finditer(chunk.text):
            partial = bool(match.group(1))
            clause_list = re.findall(r"\d+\.\d+", match.group(2))
            for cid in clause_list:
                directives.append(
                    {
                        "clause_id": cid,
                        "target_docs": target_docs,
                        "scope": "first_sentence" if partial else "full",
                        "by_doc": chunk.doc,
                        "by_page": chunk.page,
                        "by_title": chunk.title,
                        "by_priority": chunk.priority,
                        "by_chunk_id": chunk.chunk_id,
                    }
                )

    for chunk in chunks:
        if not chunk.clause_id:
            continue
        matching = [
            d
            for d in directives
            if d["clause_id"] == chunk.clause_id
            and chunk.doc in d["target_docs"]
            and d["by_priority"] > chunk.priority
        ]
        if not matching:
            continue

        # Take the highest-priority replacement directive for this clause
        matching.sort(key=lambda d: d["by_priority"], reverse=True)
        latest = matching[0]
        chunk.superseded_by.append(latest)

        if latest["scope"] == "full":
            chunk.supersession = "full"
            chunk.active_text = (
                f"[STATUS: SUPERSEDED by {latest['by_doc']} (Page {latest['by_page']}). "
                f"Do NOT cite or use this outdated rule as the current policy.]\n{chunk.text}"
            )
        else:
            chunk.supersession = "partial"
            # Split first sentence (after the clause number & heading if present) from remaining sentences
            lines = chunk.text.splitlines()
            header = lines[0] if lines else ""
            body = " ".join(lines[1:]).strip() if len(lines) > 1 else chunk.text
            # Match clause number + optional one-word title + first sentence
            sent_match = re.match(
                r"^(\d+\.\d+\s+(?:[A-Z][a-z]+\.\s+)?[^.]+\.)\s*(.*)$",
                body,
            )
            if sent_match and sent_match.group(2).strip():
                first_sent, remaining = sent_match.group(1), sent_match.group(2).strip()
                chunk.active_text = (
                    f"{header}\n"
                    f"[FIRST SENTENCE SUPERSEDED by {latest['by_doc']} (Page {latest['by_page']}): {first_sent}]\n"
                    f"[ACTIVE REMAINING RULE IN FORCE]: {chunk.clause_id} {remaining}"
                )
            else:
                chunk.active_text = (
                    f"[PARTIALLY SUPERSEDED (first sentence) by {latest['by_doc']} "
                    f"(Page {latest['by_page']}); remaining rules stay in force]\n{chunk.text}"
                )


def _normalize_token(tok: str) -> str:
    tok = ORDINAL_WORDS.get(tok, tok)
    if len(tok) > 4 and tok.endswith("ies"):
        return tok[:-3] + "y"
    if len(tok) > 4 and tok.endswith("ing"):
        return tok[:-3]
    if len(tok) > 3 and tok.endswith("ed"):
        return tok[:-2]
    if len(tok) > 3 and tok.endswith("s") and not tok.endswith("ss"):
        return tok[:-1]
    return tok


def tokenize_text(text: str, expand_synonyms: bool = False) -> list[str]:
    raw_tokens = re.findall(r"[a-z0-9]+(?:[./-][a-z0-9]+)*", text.lower())
    tokens: list[str] = []
    for raw in raw_tokens:
        if raw in STOPWORDS:
            continue
        norm = _normalize_token(raw)
        if norm in STOPWORDS or len(norm) < 2 and not norm.isdigit():
            continue
        tokens.append(norm)
        if expand_synonyms:
            for syn in DOMAIN_SYNONYMS.get(raw, []):
                tokens.append(_normalize_token(syn))
            for syn in DOMAIN_SYNONYMS.get(norm, []):
                tokens.append(_normalize_token(syn))
    return tokens


def build_index(docs_dir: Optional[Path] = None) -> CorpusIndex:
    """Load PDFs, chunk by section/clause, apply supersession, and build BM25 + TF-IDF indices."""
    pages, doc_page_counts = extract_pdf_pages(docs_dir)
    chunks: list[DocumentChunk] = []
    doc_states: dict[str, dict[str, str]] = {}

    for p in pages:
        state = doc_states.setdefault(p["doc"], {})
        chunks.extend(_split_page_into_chunks(p, state))

    apply_supersession_rules(chunks)

    known_clauses = {
        c.clause_id for c in chunks if c.clause_id and re.fullmatch(r"\d+(?:\.\d+)?", c.clause_id)
    }

    # Map normalized circular/regulation codes to doc filenames
    doc_codes: dict[str, str] = {}
    for c in chunks:
        for code in re.findall(r"\b(?:AC|EX)-\d{2}[/-]\d{4}\b|\bR\d{4}\b", c.text, re.IGNORECASE):
            doc_codes[code.upper().replace("-", "/")] = c.doc

    corpus_texts = [f"{c.title} {c.section} {c.text}" for c in chunks]
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
    if corpus_texts:
        tfidf_matrix = vectorizer.fit_transform(corpus_texts)
    else:
        tfidf_matrix = None

    bm25_chunk_tfs: list[Counter] = []
    bm25_doc_freqs: dict[str, int] = {}
    total_len = 0
    for text in corpus_texts:
        toks = tokenize_text(text, expand_synonyms=False)
        tf = Counter(toks)
        bm25_chunk_tfs.append(tf)
        total_len += len(toks)
        for t in tf:
            bm25_doc_freqs[t] = bm25_doc_freqs.get(t, 0) + 1

    avg_len = (total_len / len(chunks)) if chunks else 1.0

    return CorpusIndex(
        chunks=chunks,
        doc_page_counts=doc_page_counts,
        known_clauses=known_clauses,
        doc_codes=doc_codes,
        tfidf_vectorizer=vectorizer,
        tfidf_matrix=tfidf_matrix,
        bm25_doc_freqs=bm25_doc_freqs,
        bm25_chunk_tfs=bm25_chunk_tfs,
        bm25_avg_len=avg_len,
    )


_CORPUS_INDEX: Optional[CorpusIndex] = None


def get_index() -> CorpusIndex:
    global _CORPUS_INDEX
    if _CORPUS_INDEX is None:
        _CORPUS_INDEX = build_index()
    return _CORPUS_INDEX


def extract_query_references(
    question: str,
    known_clauses: Optional[set[str]] = None,
) -> dict[str, Any]:
    """
    Extract explicit policy clause numbers and circular/document codes while
    preventing metric decimals (e.g., 'CGPA is 8.2') from being treated as clauses.
    """
    q_lower = question.lower()
    explicit_clauses: set[str] = set()

    # 1. Explicit clause/section phrases: "clause 4.3", "clauses 7.2 and 7.3", "section 3"
    explicit_pattern = re.compile(
        r"\b(?:clause|clauses|section|sections|sec|rule|rules|regulation|sub-clause)\s+"
        r"(\d+(?:\.\d+)?(?:\s*(?:,|and)\s*\d+(?:\.\d+)?)*)",
        re.IGNORECASE,
    )
    for m in explicit_pattern.finditer(q_lower):
        for num in re.findall(r"\d+(?:\.\d+)?", m.group(1)):
            explicit_clauses.add(num)

    # 2. Bare decimals X.Y: only accept if NOT in a metric/currency/numeric-value context
    metric_context_before = re.compile(
        r"\b(?:cgpa|sgpa|gpa|grade\s*points?|marks?|score|percent(?:age)?|"
        r"rs\.?|inr|rupees?|version)\b|%|=",
        re.IGNORECASE,
    )
    immediate_value_before = re.compile(
        r"(?:is|of|:|=|>=|<=|>|<|between|from|to)\s*$",
        re.IGNORECASE,
    )
    metric_suffix_pattern = re.compile(
        r"^\s*(?:cgpa|sgpa|gpa|%|percent(?:age)?|marks?|points?|credits?|years?|months?|days?)\b",
        re.IGNORECASE,
    )
    clause_cue_near = re.compile(
        r"\b(?:clause|clauses|section|sections|sec|rule|rules|regulation|sub-clause)\b",
        re.IGNORECASE,
    )

    for m in re.finditer(r"\b(\d+\.\d+)\b", q_lower):
        num = m.group(1)
        if num in explicit_clauses:
            continue
        window_before = q_lower[max(0, m.start() - 60) : m.start()]
        # Split on sentence boundaries without breaking on decimal numbers like 7.20
        window_before = re.split(r"(?<!\d)\.(?:\s|$)|[?!]", window_before)[-1]
        immediate_before = q_lower[max(0, m.start() - 15) : m.start()]
        after = q_lower[m.end() : m.end() + 25]

        has_clause_cue = bool(clause_cue_near.search(window_before[-25:]))
        if not has_clause_cue and (
            metric_context_before.search(window_before)
            or immediate_value_before.search(immediate_before)
            or metric_suffix_pattern.search(after)
        ):
            continue
        if known_clauses is None or num in known_clauses:
            explicit_clauses.add(num)

    codes = {
        code.upper().replace("-", "/")
        for code in re.findall(r"\b(?:AC|EX)-\d{2}[/-]\d{4}\b|\bR\d{4}\b", question, re.IGNORECASE)
    }

    return {"clauses": sorted(explicit_clauses), "codes": sorted(codes)}


def _compute_bm25_scores(query_tokens: list[str], index: CorpusIndex) -> list[float]:
    n_docs = len(index.chunks)
    if n_docs == 0 or not query_tokens:
        return [0.0] * n_docs

    k1 = 1.5
    b = 0.75
    scores: list[float] = []
    for i, tf in enumerate(index.bm25_chunk_tfs):
        doc_len = sum(tf.values())
        score = 0.0
        for tok in query_tokens:
            f = tf.get(tok, 0)
            if f == 0:
                continue
            df = index.bm25_doc_freqs.get(tok, 0)
            idf = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
            denom = f + k1 * (1.0 - b + b * (doc_len / index.bm25_avg_len))
            score += idf * ((f * (k1 + 1.0)) / denom)
        scores.append(score)
    return scores


def retrieve_relevant_chunks(
    question: str,
    index: Optional[CorpusIndex] = None,
    top_k: int = 10,
    max_chunks: int = 14,
) -> list[DocumentChunk]:
    """
    Hybrid retriever combining BM25, TF-IDF cosine similarity, fixed clause/code
    matching, cross-reference expansion ('see section X'), and supersession links.
    """
    idx = index or get_index()
    chunks = idx.chunks
    if not chunks:
        return []

    refs = extract_query_references(question, idx.known_clauses)
    clause_refs = set(refs["clauses"])
    code_refs = set(refs["codes"])

    query_tokens = tokenize_text(question, expand_synonyms=True)
    bm25_raw = _compute_bm25_scores(query_tokens, idx)
    max_bm25 = max(bm25_raw) if bm25_raw else 0.0
    bm25_norm = [(s / max_bm25) if max_bm25 > 0 else 0.0 for s in bm25_raw]

    if idx.tfidf_matrix is not None:
        q_vec = idx.tfidf_vectorizer.transform([question])
        tfidf_raw = cosine_similarity(q_vec, idx.tfidf_matrix).flatten().tolist()
    else:
        tfidf_raw = [0.0] * len(chunks)
    max_tfidf = max(tfidf_raw) if tfidf_raw else 0.0
    tfidf_norm = [(s / max_tfidf) if max_tfidf > 0 else 0.0 for s in tfidf_raw]

    scored: list[tuple[float, int, DocumentChunk]] = []
    for i, chunk in enumerate(chunks):
        score = 0.5 * bm25_norm[i] + 0.5 * tfidf_norm[i]

        # Exact clause match boost
        if chunk.clause_id and chunk.clause_id in clause_refs:
            score += 3.0
        else:
            for cid in clause_refs:
                if re.search(rf"\b{re.escape(cid)}\b", chunk.text):
                    score += 0.8

        # Exact circular/regulation code boost
        for code in code_refs:
            target_doc = idx.doc_codes.get(code)
            if target_doc == chunk.doc:
                score += 1.5

        # Demote fully superseded clauses unless explicitly queried, so active rules lead
        if chunk.supersession == "full":
            score *= 0.35

        scored.append((score, i, chunk))

    scored.sort(key=lambda item: (item[0], item[2].priority), reverse=True)

    selected: list[DocumentChunk] = []
    selected_ids: set[str] = set()

    def add_chunk(c: DocumentChunk) -> None:
        if c.chunk_id not in selected_ids and len(selected) < max_chunks:
            selected.append(c)
            selected_ids.add(c.chunk_id)

    # First pass: take top_k chunks with positive relevance (or top 4 fallback if all 0)
    positive = [item for item in scored if item[0] > 0.05]
    pool = positive[:top_k] if positive else scored[:4]

    chunk_by_id = {c.chunk_id: c for c in chunks}

    for _, _, chunk in pool:
        # Ensure superseding circular chunks are added FIRST whenever an older clause matched
        for sup in chunk.superseded_by:
            sup_chunk = chunk_by_id.get(sup["by_chunk_id"])
            if sup_chunk:
                add_chunk(sup_chunk)

        add_chunk(chunk)

        # Follow explicit intra-document cross-references like "see section 3" or "see section 1"
        for ref_sec in re.findall(r"\bsee\s+section\s+(\d+)\b", chunk.text, re.IGNORECASE):
            for candidate in chunks:
                if candidate.doc == chunk.doc and candidate.clause_id == ref_sec:
                    add_chunk(candidate)

    # Also if any fee/refund/withdrawal chunk is selected, ensure Fee Table (section 1) is present
    # so base fee amounts and refund percentages can both be computed accurately.
    fee_docs = {c.doc for c in selected if c.doc_type == "policy"}
    for fdoc in fee_docs:
        for candidate in chunks:
            if candidate.doc == fdoc and candidate.clause_id == "1":
                add_chunk(candidate)

    return selected


SYSTEM_PROMPT = """You are the official Student Help Desk AI for Northfield Institute of Technology (NFIT).
Answer student questions strictly using ONLY the provided context passages retrieved from official NFIT policy documents.

RULES:
1. DOCUMENT HIERARCHY & SUPERSESSION:
   - Newer circulars override older regulations ONLY on the clauses they explicitly state they replace.
   - Any clause marked `[STATUS: SUPERSEDED by ...]` is outdated and MUST NOT be used or cited as the active rule.
   - For partially superseded clauses, obey the superseding circular for the replaced part while keeping any `[ACTIVE REMAINING RULE IN FORCE]` text valid.
   - Older clauses not replaced by any circular remain in force.

2. ACCURACY & CALCULATIONS:
   - Base every fact, number, formula, date, and fee strictly on the retrieved context passages.
   - Perform calculations carefully using the numbers and formulas in the context, showing both percentage and exact amount when both are relevant.

3. WHEN TO DECLINE (`dont_know: true`, `sources: []`):
   - Set `dont_know: true` and `sources: []` if the requested information is not present in the provided context passages.
   - Set `dont_know: true` and `sources: []` if the question asks to predict an individual student's outcome or approval (start by saying you cannot know or predict that, and you may briefly summarize the relevant general policy rules if present in the context).
   - Set `dont_know: true` and `sources: []` if the question asks you to perform an administrative action, approve an application, or change student records.

4. CITATIONS:
   - Cite only the exact PDF filename (`doc`) and 1-indexed page number (`page`) from the retrieved context headers that provide the active rule supporting your answer.
   - Do not cite a superseded clause's page when a newer circular replaced that rule.
"""


def _get_client():
    global _CLIENT
    if _CLIENT is None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError(f"GEMINI_API_KEY not found in {ENV_PATH}")
        _CLIENT = genai.Client(api_key=api_key)
    return _CLIENT

def validate_citations(
    raw_sources: list[dict[str, Any]],
    retrieved_chunks: list[DocumentChunk],
    index: CorpusIndex,
    dont_know: bool,
) -> list[dict[str, Any]]:
    """Validate and normalize citations against actual PDFs, page bounds, and retrieved chunks."""
    if dont_know:
        return []

    canonical_docs = {doc.lower(): doc for doc in index.doc_page_counts}
    stem_to_doc = {Path(doc).stem.lower(): doc for doc in index.doc_page_counts}

    retrieved_pages = {(c.doc, c.page) for c in retrieved_chunks}
    superseded_by_pages: set[tuple[str, int]] = set()
    active_pages: set[tuple[str, int]] = set()
    for c in retrieved_chunks:
        if c.supersession == "full":
            superseded_by_pages.add((c.doc, c.page))
        else:
            active_pages.add((c.doc, c.page))

    # A page is "superseded-only" in the retrieved set if every chunk from it was fully superseded
    superseded_only_pages = superseded_by_pages - active_pages

    validated: list[dict[str, Any]] = []
    seen: set[tuple[str, int]] = set()

    for item in raw_sources or []:
        raw_doc = str(item.get("doc", "")).strip()
        raw_page = item.get("page")

        doc_name = canonical_docs.get(raw_doc.lower()) or stem_to_doc.get(raw_doc.lower())
        if not doc_name:
            # Try stripping path prefixes if the model returned "documents/foo.pdf"
            base = Path(raw_doc).name.lower()
            doc_name = canonical_docs.get(base) or stem_to_doc.get(Path(base).stem)
        if not doc_name:
            continue

        try:
            page_num = int(raw_page)
        except (TypeError, ValueError):
            continue

        max_page = index.doc_page_counts.get(doc_name, 0)
        if page_num < 1 or page_num > max_page:
            continue

        key = (doc_name, page_num)
        if key not in retrieved_pages or key in superseded_only_pages or key in seen:
            continue

        seen.add(key)
        validated.append({"doc": doc_name, "page": page_num})

    return validated


def ask(question: str) -> dict[str, Any]:
    """Main entry point required by the NFIT Capstone specification."""
    clean_q = (question or "").strip()
    if not clean_q:
        return {
            "answer": "Please enter a question about NFIT regulations, fees, attendance, or examinations.",
            "sources": [],
            "dont_know": True,
        }

    index = get_index()
    relevant_chunks = retrieve_relevant_chunks(clean_q, index=index)

    if not relevant_chunks:
        return {
            "answer": "I don't know. I could not find relevant information in the NFIT policy documents.",
            "sources": [],
            "dont_know": True,
        }

    context_blocks = [
        (
            f"--- DOCUMENT: {c.doc} | PAGE: {c.page} | DATE: {c.date} | "
            f"PRIORITY: {c.priority} ({c.title}) ---\n{c.active_text}"
        )
        for c in relevant_chunks
    ]
    context_str = "\n\n".join(context_blocks)
    prompt = f"CONTEXT DOCUMENTS:\n{context_str}\n\nSTUDENT QUESTION:\n{clean_q}"

    client = _get_client()
    model_name = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"

    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=HelpDeskResponse,
            temperature=0.0,
        ),
    )

    if getattr(response, "parsed", None) is not None:
        parsed_obj = response.parsed
        result = parsed_obj.model_dump() if hasattr(parsed_obj, "model_dump") else dict(parsed_obj)
    else:
        result = json.loads(response.text)

    dont_know = bool(result.get("dont_know", False))
    sources = validate_citations(
        result.get("sources", []),
        retrieved_chunks=relevant_chunks,
        index=index,
        dont_know=dont_know,
    )

    if not dont_know and not sources:
        # If the model declined implicitly or failed to provide any valid retrieved source
        answer_lower = str(result.get("answer", "")).lower()
        if any(phrase in answer_lower for phrase in ("i don't know", "i can't know", "not mentioned", "no information")):
            dont_know = True

    return {
        "answer": str(result.get("answer", "I don't know.")).strip(),
        "sources": sources,
        "dont_know": dont_know,
    }
