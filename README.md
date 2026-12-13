# 🎓 NFIT Campus Help Desk AI

An AI-powered student help desk chatbot developed as a capstone project for **Northfield Institute of Technology (NFIT)**. The system helps students get accurate information about academic regulations, attendance requirements, examination schedules, tuition fees, and refund policies using official institutional PDF documents.

The application uses **Google Gemini 3.5 Flash-Lite**, **Pydantic Structured Outputs**, and a **Hybrid Retrieval-Augmented Generation (RAG)** pipeline to provide reliable answers with exact PDF page citations.

## ✨ Key Features

- **AI-Powered Student Assistance:** Answers student queries using an AI-powered chatbot.
- **Hybrid RAG Retrieval:** Combines clause-based matching and keyword scoring to retrieve relevant information from official PDF documents.
- **Updated Rule Detection:** Prioritizes newer administrative circulars over older academic regulations when resolving conflicting information.
- **Accurate PDF Citations:** Provides source references and page numbers to support generated answers.
- **Structured AI Responses:** Uses Pydantic to validate JSON responses containing answers, sources, and a `dont_know` flag.
- **Hallucination Prevention:** Avoids unsupported answers and handles questions outside the available knowledge base.
- **Table-Aware Retrieval:** Preserves fee, refund, and grading tables for accurate information retrieval.
- **Interactive Web Interface:** Provides a Streamlit-based chatbot for students to interact with the system.
- **Automated Question Testing:** Supports batch testing through predefined and custom question sets.
- **Evaluation System:** Uses an automated scoring script to evaluate the chatbot's response accuracy.

## 🛠️ Technologies Used

- Python
- Google Gemini 3.5 Flash-Lite
- Streamlit
- Pydantic
- Retrieval-Augmented Generation (RAG)
- Hybrid Information Retrieval
- PDF Document Processing
- JSON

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
├── helpdesk.py
├── app.py
├── run_questions.py
├── score.py
├── sample_questions.json
├── requirements.txt.txt
└── README.md
```

## 📄 Main Python Files

| File                    | Description                                                                                                |
| ----------------------- | ---------------------------------------------------------------------------------------------------------- |
| `helpdesk.py`           | Core AI engine that handles document retrieval, hybrid search, prompt instructions, and answer generation. |
| `app.py`                | Streamlit application that provides the interactive chatbot interface.                                     |
| `run_questions.py`      | Executes predefined or custom questions and generates JSON result files.                                   |
| `score.py`              | Evaluates chatbot performance by analyzing generated responses and calculating evaluation scores.          |
| `sample_questions.json` | Contains predefined sample questions used for testing and evaluating the chatbot.                          |
| `requirements.txt`      | Contains the Python libraries and dependencies required to run the project.                                |

## 📚 Knowledge Base

The chatbot uses official NFIT PDF documents as its knowledge source:

1. **Academic Regulations R2024** – Academic rules, regulations, and institutional policies.
2. **Fee and Refund Policy 2026–27** – Tuition fees, hostel fees, mess fees, and refund policies.
3. **Attendance Circular AC-07/2026** – Updated attendance requirements and condonation rules.
4. **Examination Circular EX-03/2026** – Examination schedules, hall regulations, and re-evaluation policies.

## ⚙️ Installation and Setup

### 1. Open the Project Folder

```bash
cd campus_helpdesk
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

### 3. Activate the Virtual Environment

**Windows:**

```bash
venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Gemini API Key

Create a `.env` file in the project directory and add:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Replace `your_gemini_api_key` with your actual Gemini API key. Never upload your API key or `.env` file to GitHub.

### 6. Run the Application

```bash
streamlit run app.py
```

The chatbot will open in your browser.

## 🧪 Testing and Evaluation

The project includes automated testing and evaluation using sample questions and a scoring script.

### Run Sample Questions

```bash
python run_questions.py
```

### Evaluate Chatbot Performance

```bash
python score.py
```

- **sample_questions.json:** Provides predefined questions for chatbot testing.
- **run_questions.py:** Executes the questions and generates result files.
- **score.py:** Evaluates chatbot responses and calculates performance scores.

## 🎯 Project Objective

The main objective of NFIT Campus Help Desk AI is to simplify student access to institutional information by providing a centralized, intelligent, and reliable question-answering system.

It reduces the need for students to manually search through multiple policy documents and helps them find relevant academic and administrative information quickly.

## 👩‍💻 Project Type

**Academic Capstone Project**

**Domain:** Artificial Intelligence | Generative AI | Natural Language Processing | Information Retrieval

**Institution:** Northfield Institute of Technology (NFIT)

##
