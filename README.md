# NFIT Campus Help Desk AI
### Repository: `genai-nexas-m2-capstone-aida`

A terminal-based Retrieval-Augmented Generation (RAG) assistant developed as a capstone project for **Northfield Institute of Technology (NFIT)**.

The system helps students find answers to questions about academic regulations, attendance requirements, examination procedures, tuition fees, hostel fees, and refund policies using official NFIT PDF documents. It provides answers with exact PDF filenames and page-number citations.

The application uses **Google Gemini 3.5 Flash-Lite**, **Pydantic Structured Outputs**, and a **Hybrid Retrieval-Augmented Generation (RAG)** pipeline to provide reliable responses directly through the Python terminal.

## ✨ Key Features

- **AI-Powered Student Assistance:** Answers student queries using official NFIT policy documents.
- **Hybrid RAG Retrieval:** Combines BM25, TF-IDF cosine similarity, and exact clause/code matching.
- **Dynamic Circular Supersession:** Prioritizes newer administrative circulars over older regulations when clauses are replaced.
- **PDF Citation Validation:** Provides source document filenames and 1-indexed page numbers.
- **Structured AI Responses:** Uses Pydantic to validate structured responses containing `answer`, `sources`, and a `dont_know` flag.
- **Hallucination Prevention:** Declines unsupported questions instead of generating incorrect information.
- **Table-Aware PDF Extraction:** Preserves fee, refund, and grading tables for accurate retrieval.
- **Terminal-Based Interaction:** Supports individual questions and interactive conversations.
- **Automated Testing and Evaluation:** Includes batch question execution, a custom evaluation dataset, and scoring scripts.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python 3.10+ | Main programming language |
| Google Gemini 3.5 Flash-Lite | AI-powered answer generation |
| Google Gen AI SDK | Gemini API integration |
| Pydantic | Structured response validation |
| PyPDF | PDF text extraction |
| Scikit-learn | TF-IDF similarity calculation |
| BM25 | Keyword-based document retrieval |
| JSON | Question sets and structured responses |

## 📁 Project Structure

```text
genai-nexas-m2-capstone-aida/
│
├── documents/
│   ├── circular_AC-07-2026_attendance.pdf
│   ├── circular_EX-03-2026_examinations.pdf
│   ├── nfit_academic_regulations_r2024.pdf
│   └── nfit_fee_and_refund_policy_2026-27.pdf
│
├── eval/
│   ├── test_set.json
│   ├── evaluate.py
│   └── experiments.md
│
├── helpdesk/
│   ├── __init__.py
│   └── pipeline.py
│
├── .env.example
├── .gitignore
├── ask.py
├── run_questions.py
├── score.py
├── requirements.txt
└── README.md
```

**Note:** The actual `.env` file is stored locally and excluded from GitHub. Evaluation result files are generated when the testing scripts are executed. Python-generated `__pycache__` folders are not required in the repository.

## 📄 Main Components

| File | Description |
|---|---|
| `ask.py` | Main terminal interface for asking individual questions or starting an interactive session. |
| `helpdesk/pipeline.py` | Core RAG pipeline responsible for PDF extraction, document retrieval, Gemini integration, and citation validation. |
| `helpdesk/__init__.py` | Initializes the helpdesk Python package. |
| `run_questions.py` | Executes multiple questions from a JSON file and saves the generated results. |
| `score.py` | Evaluates chatbot responses and calculates a score out of 50. |
| `eval/test_set.json` | Contains the custom evaluation questions and expected answers. |
| `eval/evaluate.py` | Runs and evaluates the custom test dataset. |
| `eval/experiments.md` | Documents pipeline experiments and verification results. |
| `requirements.txt` | Contains the Python package dependencies. |
| `.env.example` | Provides the environment variable configuration template. |
| `.gitignore` | Excludes sensitive files, virtual environments, and generated outputs from Git. |

## 📚 Knowledge Base

The chatbot uses four official NFIT PDF documents stored in the `documents/` directory.

**Academic Regulations R2024**

Contains academic rules, examination regulations, attendance requirements, malpractice policies, and grading information.

**Fee and Refund Policy 2026–27**

Contains tuition fees, hostel room rent, mess advance, caution deposits, and refund policies.

**Attendance Circular AC-07/2026**

Contains updated attendance requirements and attendance condonation rules.

**Examination Circular EX-03/2026**

Contains updated examination and re-evaluation procedures.

The system identifies replaced clauses and prioritizes the latest applicable circulars while retaining older regulations that remain valid.

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone <your-github-repository-url>
cd genai-nexas-m2-capstone-aida
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

The project dependencies specified in `requirements.txt` are:

```text
google-genai==3.6.1
pydantic==2.14.4
pypdf==7.2.0
scikit-learn==1.6.1
```

### 4. Configure the Gemini API Key

Create a `.env` file in the project root directory using `.env.example` as a template.

Add your Gemini API key:

```env
GEMINI_API_KEY=your-gemini-api-key-here
GEMINI_MODEL=gemini-3.5-flash-lite
```

**Important:** Never upload your actual `.env` file or expose your Gemini API key publicly on GitHub.

## 🚀 Running the Application

The NFIT Campus Help Desk AI can be executed directly through the Python terminal.

### Ask a Single Question

```bash
python ask.py "What does 9.3 say?"
```

The chatbot processes the question and returns a structured JSON response containing the answer, source citations, and `dont_know` status.

### Start an Interactive Session

```bash
python ask.py
```

You can ask multiple questions in the terminal.

Type `exit` or `quit` to terminate the session.

## 🧪 Testing and Evaluation

The project includes automated testing scripts to evaluate answer accuracy, source retrieval, and the chatbot's ability to identify unanswerable questions.

### 1. Run the Custom Evaluation Questions

Use the existing evaluation dataset:

```bash
python run_questions.py eval/test_set.json eval/test_results.json
```

This executes the questions in `eval/test_set.json` and saves the generated answers in `eval/test_results.json`.

### 2. Calculate the Evaluation Score

```bash
python score.py eval/test_set.json eval/test_results.json
```

The scoring script compares the generated answers with the expected answers and calculates the evaluation score.

### 3. Run the Complete Evaluation Script

```bash
python eval/evaluate.py
```

The evaluation script runs the custom test dataset and generates an evaluation report.

### Evaluation Criteria

The scoring system uses a total of 50 points.

| Evaluation Criteria | Maximum Points |
|---|---:|
| Correct answers | 30 |
| Correct source citations | 10 |
| Correctly identifying unanswerable questions | 10 |
| **Total** | **50** |

### Evaluation Coverage

The custom evaluation dataset covers:

- Exact clause retrieval, including bare clause references such as `9.3`.
- Newer circulars replacing older regulations.
- Older clauses that remain valid.
- Attendance percentage and condonation fee questions.
- Examination and re-evaluation rules.
- Table-based grading and fee calculations.
- Questions requiring information from multiple document sections.
- Unsupported questions and hallucination prevention.

## 🎯 Project Objective

The main objective of NFIT Campus Help Desk AI is to simplify student access to institutional information through an intelligent and reliable question-answering system.

Instead of manually searching through multiple PDF documents, students can ask questions in natural language and receive relevant answers with supporting document citations.

The system aims to improve information accessibility, reduce manual searching, and provide accurate responses based on official institutional documents.

## 🔮 Future Enhancements

- Develop a web-based chatbot interface.
- Add support for additional institutional documents.
- Improve document retrieval and answer accuracy.
- Introduce student authentication.
- Expand support for multilingual student queries.
- Improve handling of complex questions involving multiple policies.

## 👩‍💻 Project Information

- **Project Name:** NFIT Campus Help Desk AI
- **Repository Name:** `genai-nexas-m2-capstone-aida`
- **Project Type:** Academic Capstone Project
- **Institution:** Northfield Institute of Technology (NFIT)
- **Domain:** Artificial Intelligence, Generative AI, Natural Language Processing, and Information Retrieval
- **Programming Language:** Python
- **AI Model:** Google Gemini 3.5 Flash-Lite

---

**Developed as an Academic Capstone Project.**
