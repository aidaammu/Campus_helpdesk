# 🎓 NFIT Campus Help Desk AI

An AI-powered student help desk chatbot developed as a capstone project for **Northfield Institute of Technology (NFIT)**. The system helps students get accurate information about academic regulations, attendance requirements, examination schedules, tuition fees, and refund policies using official institutional PDF documents.

The application uses **Google Gemini 3.5 Flash-Lite**, **Pydantic Structured Outputs**, and a **Hybrid Retrieval-Augmented Generation (RAG)** pipeline to provide reliable answers with exact PDF page citations.

The project runs directly through the **Python terminal**, allowing students to interact with the chatbot and receive answers without requiring a Streamlit interface.

## ✨ Key Features

- **AI-Powered Student Assistance:** Answers student queries using an AI-powered chatbot.
- **Hybrid RAG Retrieval:** Combines clause-based matching and keyword scoring to retrieve relevant information from official PDF documents.
- **Updated Rule Detection:** Prioritizes newer administrative circulars over older academic regulations when resolving conflicting information.
- **Accurate PDF Citations:** Provides source references and page numbers to support generated answers.
- **Structured AI Responses:** Uses Pydantic to validate structured responses containing answers, sources, and a `dont_know` flag.
- **Hallucination Prevention:** Avoids unsupported answers and handles questions outside the available knowledge base.
- **Table-Aware Retrieval:** Preserves fee, refund, and grading tables for accurate information retrieval.
- **Terminal-Based Interaction:** Allows users to ask questions and receive answers directly through the Python terminal.
- **Automated Question Testing:** Supports batch testing through predefined and custom question sets.
- **Evaluation System:** Uses an evaluation script to analyze chatbot responses and calculate performance scores.

## 🛠️ Technologies Used

- Python
- Google Gemini 3.5 Flash-Lite
- Pydantic
- Retrieval-Augmented Generation (RAG)
- Hybrid Information Retrieval
- PDF Document Processing
- JSON
- Environment Variables (`.env`)

## 📁 Project Structure

```text
campus_helpdesk/
│
├── documents/
│   ├── nfit_academic_regulations_r2024.pdf
│   ├── nfit_fee_and_refund_policy_2026-27.pdf
│   ├── circular_AC-07-2026_attendance.pdf
│   └── circular_EX-03-2026_examinations.pdf
│
├── eval/
│   └── evaluate.py
│
├── helpdesk.py
├── ask.py
├── run_questions.py
├── sample_questions.json
│
├── requirements.txt
├── .env
├── .env.example
├── .gitignore
└── README.md
```

## 📄 Main Python Files

| File                    | Description                                                                                                   |
| ----------------------- | ------------------------------------------------------------------------------------------------------------- |
| `helpdesk.py`           | Core AI engine responsible for document retrieval, hybrid search, prompt instructions, and answer generation. |
| `ask.py`                | Provides the terminal-based chatbot interface for asking questions.                                           |
| `run_questions.py`      | Executes predefined or custom questions and generates JSON result files.                                      |
| `eval/evaluate.py`      | Evaluates chatbot responses and calculates performance scores.                                                |
| `sample_questions.json` | Contains predefined sample questions used for testing and evaluation.                                         |
| `requirements.txt`      | Contains the Python libraries and dependencies required to run the project.                                   |
| `.env.example`          | Provides an example configuration for environment variables.                                                  |
| `.gitignore`            | Specifies files and folders that should be excluded from GitHub.                                              |

## 📚 Knowledge Base

The chatbot uses official NFIT PDF documents as its knowledge source:

1. **Academic Regulations R2024** – Academic rules, regulations, and institutional policies.
2. **Fee and Refund Policy 2026–27** – Tuition fees, hostel fees, mess fees, and refund policies.
3. **Attendance Circular AC-07/2026** – Updated attendance requirements and condonation rules.
4. **Examination Circular EX-03/2026** – Examination schedules, hall regulations, and re-evaluation policies.

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone <your-github-repository-url>
```

### 2. Open the Project Folder

```bash
cd campus_helpdesk
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Virtual Environment

**Windows:**

```bash
venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt.txt
```

### 6. Configure Gemini API Key

Create a copy of `.env.example` and rename it to `.env`.

Add your Gemini API key:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Replace `your_gemini_api_key` with your actual Gemini API key.

**Important:** Never upload your `.env` file or API key to GitHub. The `.env` file is excluded using `.gitignore`.

### 7. Run the Application

Run the following command in your activated Python environment:

```bash
python helpdesk.py
```

The chatbot will start directly in the Python terminal. Students can enter their questions and receive AI-generated answers with relevant PDF source citations.

## 🧪 Testing and Evaluation

The project includes automated question testing and an evaluation system to assess chatbot performance.

### Run Sample Questions

```bash
python run_questions.py
```

This executes predefined questions from `sample_questions.json` and generates response results.

### Run Evaluation

To evaluate chatbot performance, execute:

```bash
python eval/evaluate.py
```

The evaluation script analyzes generated chatbot responses and calculates performance scores.

### Testing Components

- **sample_questions.json:** Contains predefined questions for chatbot testing.
- **run_questions.py:** Executes questions and generates result files.
- **eval/evaluate.py:** Evaluates chatbot responses and calculates performance scores.

## 🔐 Environment Configuration

The project uses environment variables to securely store sensitive configuration details.

Example `.env.example`:

```env
GEMINI_API_KEY=your_gemini_api_key
```

The actual `.env` file should contain your private API key and must not be committed to GitHub.

## 🚫 Git Ignore Configuration

The `.gitignore` file prevents unnecessary and sensitive files from being uploaded to the repository.

Example:

```gitignore
# Environment variables
.env
.env.*

!.env.example

# Python virtual environment
venv/
.venv/

# Python cache
__pycache__/
*.py[cod]

# Evaluation cache
eval/__pycache__/

# Generated evaluation results
eval/results/
results/
output/

# IDE files
.vscode/
.idea/

# Operating system files
.DS_Store
Thumbs.db
```

## 🎯 Project Objective

The main objective of NFIT Campus Help Desk AI is to simplify student access to institutional information by providing a centralized, intelligent, and reliable question-answering system.

It reduces the need for students to manually search through multiple policy documents and helps them find relevant academic and administrative information quickly.

## 🚀 Future Enhancements

- Develop a web-based chatbot interface.
- Add support for additional institutional documents.
- Improve retrieval accuracy and response evaluation.
- Introduce student authentication.
- Expand support for multilingual student queries.

## 👩‍💻 Project Information

**Project Type:** Academic Capstone Project

**Domain:** Artificial Intelligence | Generative AI | Natural Language Processing | Information Retrieval

**Institution:** Northfield Institute of Technology (NFIT)
