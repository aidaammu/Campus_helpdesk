# Evaluation & Experiments Log — NFIT Campus Help Desk AI

## 1. Baseline Issues Identified

Before refactoring, the initial prototype had several structural and retrieval defects:

1. **Repo & Entry-Point Mismatches:** `helpdesk` was a single extensionless file, `ask.py` was missing, `run_question.py` and `sample_question.json` were misnamed, `requirements.txt.txt` was empty, a Streamlit UI (`app.py`) was present despite the terminal-only requirement, `eval/test_set.json` was missing, and `CONTRACT.md` referenced by `score.py` was missing.
2. **Environment Handling:** `.env` was not loaded and `GEMINI_MODEL` was hardcoded instead of reading `GEMINI_API_KEY` and `GEMINI_MODEL` from environment variables.
3. **Hardcoded Policy Facts in System Prompt:** `SYSTEM_PROMPT` contained hardcoded attendance thresholds (`80%`), condonation/photocopy fees (`Rs 1,000`, `Rs 500`), refund math (`Rs 62,500`), and CGPA formulas instead of relying purely on retrieved PDF content.
4. **Naive Retrieval & Top-5 Cutoff:** Substring token scoring (`+2` per substring match) plus a hard `[:5]` page cutoff risked missing relevant sections/tables or ranking irrelevant pages higher.
5. **Decimal Clause False Positives:** `re.findall(r"\b\d+\.\d+\b", q_lower)` misclassified decimal metrics like `CGPA 8.2` as policy clause `8.2`.
6. **Table Loss in PDF Extraction:** Default `pypdf` extraction collapsed column spacing in the Fee Schedule, Tuition Refund, and Grades tables.
7. **Unvalidated Citations:** Returned `(doc, page)` pairs were not checked against loaded filenames, page bounds, retrieved chunks, or supersession status.

---

## 2. Pipeline Improvements Implemented (`helpdesk/pipeline.py`)

| Experiment / Change | Implementation Details |
| --- | --- |
| **Table-Aware PDF Extraction** | Switched to `page.extract_text(extraction_mode="layout")`, stripped boilerplate running footers, joined wrapped paragraph lines, and formatted aligned multi-column blocks as Markdown tables (`| col | ... |`) while preserving 1-indexed page numbers from `PdfReader`. Supports both `documents/` and `data/` folders. |
| **Section & Clause Chunking** | Split each page into section/clause chunks carrying parent section titles and document metadata (`65` chunks across `6` pages in `4` PDFs). |
| **Dynamic Circular Supersession** | Added `apply_supersession_rules()` to parse explicit `replaces ... clauses ...` directives from circular text and resolve target documents (`R2024`). Marks replaced clauses (`3.1`, `3.3`, `7.2`, `7.3` full; `3.5` first-sentence partial) without affecting non-targeted documents (e.g., Fee Policy `3.1`, `3.3`) or unreplaced R2024 clauses (`3.2`, `3.4`, `3.6`, `7.1`, `7.4`). |
| **Context-Aware Clause Detector** | `extract_query_references()` extracts explicit `clause`/`section` references and bare clause IDs like `"9.3"`, while suppressing bare decimals in metric/currency contexts (`CGPA 8.2`, `SGPA 7.20 or 8.4`). |
| **Hybrid Retrieval & Cross-Reference Expansion** | Combined BM25 + TF-IDF cosine similarity (unigrams & bigrams) + exact clause/code boosts, raised retrieval pool to `top_k=10` (up to `max_chunks=14`), and automatically pulled in superseding circular chunks and `"see section X"` / fee schedule cross-references. |
| **Grounded Prompt & Citation Validator** | Removed all hardcoded policy facts from `SYSTEM_PROMPT`. Added `validate_citations()` to normalize filenames, verify `1 <= page <= num_pages`, require presence in retrieved active chunks, force `sources = []` when `dont_know` is `True`, and force `dont_know = True` whenever no valid retrieved source remains after validation. |
| **Fresh-Venv Dependency Fix** | Fresh virtual environment testing caught `ModuleNotFoundError: No module named 'dotenv'`. Added `python-dotenv==1.2.4` to `requirements.txt` and removed the redundant top-level `load_dotenv(override=True)` call so `load_env_file()` handles `.env` loading cleanly with `override=False`. |

---

## 3. Observed Offline Verification Results

All offline checks passed on the 4 PDFs (`6` pages, `65` chunks), `sample_questions.json` (`10` questions), and `eval/test_set.json` (`10` questions):

### A. PDF Table & Page Extraction
- Verified `doc_page_counts`:
  - `nfit_academic_regulations_r2024.pdf`: `3` pages
  - `nfit_fee_and_refund_policy_2026-27.pdf`: `1` page
  - `circular_AC-07-2026_attendance.pdf`: `1` page
  - `circular_EX-03-2026_examinations.pdf`: `1` page
- Verified intact Markdown tables extracted for:
  - Fee Schedule (`| Tuition fee | Rs 1,25,000 | In part, see section 3 |`)
  - Tuition Withdrawal Refund Schedule (`| In week 3 or week 4 of classes | 50% |`)
  - Grades Table (`| 90 to 100 | O (Outstanding) | 10 |`)

### B. Clause Detection (`extract_query_references`)
- `"My CGPA is 8.2. What is that as a percentage?"` -> `clauses = []` (decimal `8.2` ignored)
- `"What if my SGPA is 7.20 or 8.4?"` -> `clauses = []` (both decimals ignored)
- `"What does clause 4.3 of the regulations say?"` -> `clauses = ["4.3"]`
- `"Do clauses 7.2 and 7.3 apply?"` -> `clauses = ["7.2", "7.3"]`
- `"What does 9.3 say?"` -> `clauses = ["9.3"]`

### C. Circular Supersession Precision
- Dynamically detected exact R2024 supersessions:
  - `nfit_academic_regulations_r2024.pdf:p1:3.1` -> `full` (by `circular_AC-07-2026_attendance.pdf` page 1, item 1)
  - `nfit_academic_regulations_r2024.pdf:p1:3.3` -> `full` (by `circular_AC-07-2026_attendance.pdf` page 1, item 2)
  - `nfit_academic_regulations_r2024.pdf:p1:3.5` -> `partial` (first sentence replaced by `circular_AC-07-2026_attendance.pdf` page 1, item 3; remaining detention/DT rules remain active)
  - `nfit_academic_regulations_r2024.pdf:p2:7.2` -> `full` (by `circular_EX-03-2026_examinations.pdf` page 1, item 5)
  - `nfit_academic_regulations_r2024.pdf:p2:7.3` -> `full` (by `circular_EX-03-2026_examinations.pdf` page 1, item 5)
- Confirmed `nfit_fee_and_refund_policy_2026-27.pdf` clauses `3.1` and `3.3` remain `none` (active).

### D. Retrieval Coverage (`sample_questions.json` & `eval/test_set.json`)
- `sample_questions.json`: **8/8** answerable questions (`S01`–`S08`) retrieved their expected active `(doc, page)` source (`S01` retrieved both Fee Section 1 `Rs 1,25,000` and Section 3 `50%`).
- `eval/test_set.json`: **8/8** answerable questions (`T01`–`T08`, including bare clause `"9.3"`) ranked the exact expected active `(doc, page)` source at **#1**.

### E. Citation Bug Fix & Clause 3.5 Partial Replacement Checks
- **Citation Bug Fix (`dont_know = True` when no valid sources remain):**
  - All invalid/hallucinated sources (`nonexistent.pdf`, page `99`) with non-decline answer text -> `sources: []`, `dont_know: True` (previously stayed `False` unless specific phrases appeared).
  - Empty `sources: []` with non-decline answer text -> `sources: []`, `dont_know: True`.
  - Superseded-only retrieved page (`nfit_academic_regulations_r2024.pdf:p1:3.1`) -> filtered to `[]`.
  - Mixed invalid + valid sources -> invalid stripped, valid retained, `dont_know: False`.
- **Clause 3.5 Partial Replacement (Offline & Live Gemini):**
  - Verified `nfit_academic_regulations_r2024.pdf:p1:3.5` has `supersession="partial"` with first sentence (`below 65%`) marked superseded by `circular_AC-07-2026_attendance.pdf (Page 1)` and remaining rules (`may not write the end-semester examination`, `must register for it again`, `grade card shows DT`) kept under `[ACTIVE REMAINING RULE IN FORCE]`.
  - Verified `circular_AC-07-2026_attendance.pdf:p1:item-3` (`below 70%`) remains active (`supersession="none"`), and unaffected clauses (`R2024` `3.2`, `3.4`, `3.6`; `Fee Policy` `3.1`, `3.3`) remain `none`.
  - All 5 Clause 3.5 test queries ranked `circular_AC-07-2026_attendance.pdf:p1:item-3` **#1** and `nfit_academic_regulations_r2024.pdf:p1:3.5` **#2**, and `validate_citations()` accepted both citations.
  - All 3 live Gemini queries (including `"If I have 68% attendance in a course, am I detained and what will my grade card show?"`) correctly answered **detained** (`< 70%`), cannot write ESE / must re-register, grade card shows **DT**, and cited both `circular_AC-07-2026_attendance.pdf` p1 and `nfit_academic_regulations_r2024.pdf` p1.

### F. Fresh Virtual Environment Check
- Created a fresh Python 3.13.3 virtual environment and ran `pip install -r requirements.txt`:
  - **Before fix:** `import helpdesk` failed with `ModuleNotFoundError: No module named 'dotenv'` because `python-dotenv` was missing from `requirements.txt`.
  - **After fix:** Added `python-dotenv==1.2.4` to `requirements.txt`; `pip check` reported `No broken requirements found.`, and all offline unit tests plus live Gemini calls passed from the fresh environment.

---

## 4. Live Gemini Evaluation Results (Before vs. After)

Both the baseline (`b96db3e:helpdesk.py`) and the refactored pipeline (`helpdesk/pipeline.py` with the citation bug fix and `python-dotenv` fix) were evaluated end-to-end against **Gemini 3.5 Flash-Lite** (`temperature=0.0`) and scored with `score.py` on 2026-12-19:

### `sample_questions.json` (10 questions: 8 document, 2 decline)

| Metric | Before (`b96db3e:helpdesk.py`) | After (`helpdesk/pipeline.py`) | Delta |
| :--- | :---: | :---: | :---: |
| **correct answers (30)** | 30.0 | 30.0 | +0.0 |
| **right sources (10)** | 10.0 | 10.0 | +0.0 |
| **knows when to say no (10)** | 10.0 | 10.0 | +0.0 |
| **total (50)** | **50.0** | **50.0** | **+0.0** |

### `eval/test_set.json` (10 questions: 8 document, 2 decline)

| Metric | Before (`b96db3e:helpdesk.py`) | After (`helpdesk/pipeline.py`) | Delta |
| :--- | :---: | :---: | :---: |
| **correct answers (30)** | 26.2 | 30.0 | +3.8 |
| **right sources (10)** | 10.0 | 10.0 | +0.0 |
| **knows when to say no (10)** | 10.0 | 10.0 | +0.0 |
| **total (50)** | **46.2** | **50.0** | **+3.8** |

*Note on `T01` (`"What does 9.3 say?"`):* The baseline answer was semantically right but phrased `"cancellation of the examinations"`, which missed `score.py`'s literal `must_include` check for `"cancelled"`/`"canceled"`. The refactored pipeline quoted `"are cancelled."` verbatim, passing all 10/10 questions.

Commands used to reproduce:

```bash
python ask.py "What does 9.3 say?"
python run_questions.py sample_questions.json results.json
python score.py sample_questions.json results.json
python eval/evaluate.py eval/test_set.json eval_report.md
```
