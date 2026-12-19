# NFIT Campus Help Desk AI

A terminal-based Retrieval-Augmented Generation (RAG) assistant developed as a capstone project for **Northfield Institute of Technology (NFIT)**. It answers student questions about academic regulations, attendance rules, examination procedures, tuition fees, and refund policies strictly from the official NFIT PDF documents, citing the exact PDF filename and 1-indexed page number.

The application uses **Google Gemini 3.5 Flash-Lite**, **Pydantic Structured Outputs**, and a **Hybrid Retrieval-Augmented Generation (RAG)** pipeline to provide reliable answers directly from the Python terminal.

## ✨ Key Features

- **AI-Powered Student Assistance:** Answers student queries strictly from official NFIT policy documents.
- **Hybrid RAG Retrieval:** Combines BM25, TF-IDF cosine similarity, and exact clause/code matching to retrieve relevant information.
- **Dynamic Circular Supersession:** Prioritizes newer administrative circulars over older academic regulations when resolving replaced clauses.
- **Accurate PDF Citations:** Validates returned source filenames and 1-indexed page numbers against retrieved active chunks.
- **Structured AI Responses:** Uses Pydantic to validate JSON responses containing `answer`, `sources`, and a `dont_know` flag.
- **Hallucination Prevention:** Declines unsupported or out-of-scope questions and clears `sources` when `dont_know` is `true`.
- **Table-Aware PDF Extraction:** Preserves fee, refund, and grading tables as Markdown tables for accurate retrieval.
- **Terminal-Based Interaction:** Supports single-question CLI calls and an interactive terminal session via `ask.py`.
- **Automated Testing & Evaluation:** Includes batch testing (`run_questions.py`), a custom evaluation set (`eval/test_set.json`), and scoring via `score.py` and `eval/evaluate.py`.

## 🛠️ Technologies Used

- Python (3.10+)
- Google Gemini 3.5 Flash-Lite (`google-genai`)
- Pydantic
- `pypdf`
- `scikit-learn` (TF-IDF) & BM25 Hybrid Retrieval
- `python-dotenv` (`.env` configuration)
- JSON

## 📁 Project Structure

```text
genai-nexas-m2-capstone-aida/
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── ask.py
├── run_questions.py
├── score.py
├── documents/
│   ├── circular_AC-07-2026_attendance.pdf
│   ├── circular_EX-03-2026_examinations.pdf
│   ├── nfit_academic_regulations_r2024.pdf
│   └── nfit_fee_and_refund_policy_2026-27.pdf
├── helpdesk/
│   ├── __init__.py
│   └── pipeline.py
└── eval/
    ├── test_set.json
    ├── evaluate.py
    └── experiments.md
```

## 📄 Main Components

| Path | Purpose |
| --- | --- |
| `helpdesk/pipeline.py` | Core RAG pipeline (`ask(question)`): `.env` loading, layout PDF extraction with Markdown tables, clause-aware chunking, dynamic circular supersession, BM25 + TF-IDF hybrid retrieval, Gemini structured JSON output, and citation validation. |
| `ask.py` | Terminal entry point for single questions or interactive mode (`python ask.py "your question"`). |
| `run_questions.py` | Batch runner: `python run_questions.py <questions.json> <results.json>`. |
| `score.py` | Official 50-point scoring script (`python score.py <questions.json> <results.json>`). |
| `eval/test_set.json` | Custom 10-question evaluation set covering bare clauses (`9.3`), newer circular overrides, unreplaced older clauses, table math, and decline cases. |
| `eval/evaluate.py` | Runs `ask()` on a question set (`eval/test_set.json` by default), scores with `score.py`, and writes a report. |
| `eval/experiments.md` | Documented pipeline changes, experiments, and verification results. |
| `requirements.txt` | Python dependencies required to run the project. |
| `.env.example` | Example environment configuration template. |
| `.gitignore` | Specifies files and folders excluded from Git (including `.env` and generated outputs). |

## 📚 Knowledge Base

The chatbot uses four official NFIT PDF documents stored in `documents/`:

1. **Academic Regulations R2024** (`nfit_academic_regulations_r2024.pdf`) – Academic rules, regulations, and institutional policies.
2. **Fee and Refund Policy 2026–27** (`nfit_fee_and_refund_policy_2026-27.pdf`) – Tuition fees, hostel fees, mess fees, and refund policies.
3. **Attendance Circular AC-07/2026** (`circular_AC-07-2026_attendance.pdf`) – Updated attendance requirements and condonation rules.
4. **Examination Circular EX-03/2026** (`circular_EX-03-2026_examinations.pdf`) – Examination schedules, hall regulations, and re-evaluation policies.

## ⚙️ Installation and Setup

1. **Create and activate a virtual environment (Python 3.10+):**

   ```bash
   python -m venv .venv
   ```

   **Windows (PowerShell):**

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

2. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

3. **Configure `.env`:**

   Copy `.env.example` to `.env` and add your Gemini API key (never commit `.env` to GitHub):

   ```env
   GEMINI_API_KEY=your-gemini-api-key-here
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```

## 🚀 Running from the Terminal

### Ask a Single Question

```bash
python ask.py "What does 9.3 say?"
```

### Start an Interactive Session

```bash
python ask.py
```

Type `exit` or `quit` to stop the session.

## 🧪 Testing and Evaluation

### Run & Score a Question Set

```bash
python run_questions.py sample_questions.json results.json
python score.py sample_questions.json results.json
```

### Run & Score the Custom Evaluation Set

```bash
python eval/evaluate.py eval/test_set.json eval_report.md
```

### Verification Summary

- **Offline Retrieval & Pipeline Verification:**
  - `sample_questions.json`: **8/8** answerable questions retrieve the exact expected active `(doc, page)` source as top results (`S01`–`S08`), and context-aware clause detection filters decimal metrics (`CGPA 8.2` -> `[]`, `clause 4.3` -> `["4.3"]`).
  - `eval/test_set.json`: **8/8** answerable questions (`T01`–`T08`, including bare clause `"9.3"`) rank the exact expected active `(doc, page)` source at **#1**, with dynamic supersession isolating only replaced R2024 clauses (`3.1`, `3.3`, partial `3.5`, `7.2`, `7.3`).
- **Live `score.py` Run (requires `GEMINI_API_KEY` in `.env`):**
  - Run `python run_questions.py sample_questions.json results.json` and `python score.py sample_questions.json results.json` after setting `.env` to record live scores (see [eval/experiments.md](eval/experiments.md)).

## 🎯 Project Objective

The main objective of NFIT Campus Help Desk AI is to simplify student access to institutional information by providing a centralized, intelligent, and reliable question-answering system. It reduces the need for students to manually search through multiple policy documents and helps them find accurate academic and administrative information quickly.

## 🔮 Future Enhancements

- Add a web-based chatbot interface.
- Add support for additional institutional documents.
- Improve retrieval accuracy and automated evaluation.
- Introduce student authentication.
- Expand support for multilingual student queries.

## 👩‍💻 Project Information

- **Project Type:** Academic Capstone Project
- **Domain:** Artificial Intelligence | Generative AI | Natural Language Processing | Information Retrieval
- **Institution:** Northfield Institute of Technology (NFIT)
