# CampusConnect AI: College FAQ Chatbot Using NLP

A full-stack, production-grade **College FAQ Chatbot** built with **Python, Flask, NLTK, Scikit-learn TF-IDF, and Cosine Similarity**.

---

## 🌟 Key Features

1. **Intelligent NLP Preprocessing Pipeline (`nlp/preprocessor.py`)**:
   - Tokenization with **NLTK `word_tokenize`**.
   - Stopword filtering using **NLTK English Stopwords** (with resilient offline fallback).
   - Lemmatization via **WordNetLemmatizer** (normalizing verbs and nouns).
   - Domain synonym canonicalization (e.g., `examinations` -> `exam`, `tuition` -> `fee`, `datesheet` -> `schedule`, `dorm` -> `hostel`).

2. **TF-IDF & Cosine Similarity Engine (`chatbot_engine.py`)**:
   - Sublinear Term Frequency (`sublinear_tf=True`) and N-Gram range `(1, 3)` (captures unigrams, bigrams, and trigrams).
   - Heavy weighting on question structure and key terms.
   - Dynamic confidence calculation with token-overlap validation (prevents false-positive matches on long unrelated queries).
   - Intelligent **Fallback System**: When confidence is below threshold, provides polite fallback guidance, college helpdesk contacts, and suggests the top 3 closest related questions.

3. **Expanded Knowledge Base (`data/college_faq.csv`)**:
   - **64 detailed, authentic sample FAQs** spanning 8 essential college domains:
     - 🎓 **Admissions & Eligibility** (UG applications, criteria, lateral entry, documents, quota, deadlines)
     - 📚 **Academics & Grading** (CGPA calculation, 75% attendance rule, medical leave, branch change, credits)
     - 📝 **Examinations & Evaluation** (Schedules, hall tickets, revaluation, backlogs, transcripts, duplicate degree)
     - 💳 **Fees & Financial Aid** (Tuition fees, UPI/Net Banking payment, installments, scholarships, loan letters)
     - 💼 **Placements & Internships** (Recruiters, packages, eligibility, summer internships, NOC letters, mock interviews)
     - 🏠 **Hostel & Campus Life** (Curfew hours, mess food, laundry, gym, tech/cultural fests, student clubs)
     - 📖 **Library & IT Services** (Library hours, book borrowing, IEEE digital access, campus Wi-Fi, lab timings, ID replacement)
     - 🏥 **Student Support & Health** (Campus clinic, ambulance helpline, counseling, anti-ragging, bus passes, lost and found)

4. **Modern Responsive Web Interface (`templates/` & `static/`)**:
   - **Clickable Suggestions**: Every click on suggestion chips, welcome pills, or category items instantly triggers the Python NLP backend and displays the answer.
   - **Interactive Chat Flow**: User message bubbles, Assistant bubbles with category tags, confidence badges (e.g. `92% Match`), response timestamps, and feedback icons.
   - **Working Clear Chat Button**: Resets chat history and restores the welcoming state.
   - **Chat History Persistence**: Preserves conversations across page refreshes via `localStorage`.
   - **Export Chat Transcript**: One-click download of conversation history as a text file.
   - **FAQ Directory Modal**: Browse all 64 categorized FAQs with real-time keyword search and an **"Ask Chatbot"** one-click query button.
   - **Theme Toggle**: Clean Light mode and sleek Dark mode.

---

## 📁 VS Code Folder Structure

```text
college_faq_chatbot/
│
├── data/
│   └── college_faq.csv         # 64 verified FAQs across 8 categories
│
├── nlp/
│   ├── __init__.py             # NLP module init
│   └── preprocessor.py        # NLTK tokenization, lemmatization & synonym mapping
│
├── static/
│   ├── css/
│   │   └── style.css          # Glassmorphic, modern responsive styling & animations
│   └── js/
│       └── app.js             # Client logic: API fetch, localStorage, chat rendering
│
├── templates/
│   └── index.html             # HTML5 responsive interface with accessibility tags
│
├── app.py                     # Flask web app and REST API (/api/chat, /api/faqs, etc.)
├── chatbot_engine.py          # TF-IDF & Cosine Similarity NLP matching engine
├── requirements.txt           # Python dependencies (Flask, scikit-learn, nltk, pandas)
├── test_chatbot.py            # Automated unittest test suite (18 unit/integration tests)
└── README.md                  # Project documentation & run guide
```

---

## 🛠️ Issues Inspected & Fixed from Previous Version

| Issue in Previous Project | Root Cause | Solution Implemented |
| :--- | :--- | :--- |
| **Streamlit Framework Glitches** | Streamlit re-renders entire script on button clicks, breaking state and UI layout. | Replaced with clean **Flask REST API** + modern frontend with instant asynchronous updates (`fetch`). |
| **Broken Unicode Emojis** | Mangled character encodings (e.g. `dYZ"`, `dY'<`, `dY-?`). | Replaced with clean FontAwesome 6 icons and native UTF-8 emojis. |
| **Sparse FAQ Dataset** | Only 10 generic, unhelpful questions. | Expanded to **64 detailed, university-grade FAQs** covering 8 complete categories. |
| **No Lemmatization** | Words like `examinations` vs `exam` or `fees` vs `fee` failed to match. | Integrated **NLTK WordNetLemmatizer** and domain canonicalization dictionary. |
| **False-positive Matches** | Any query sharing 1 random word triggered irrelevant answers. | Added **multi-word token overlap verification** and calibrated similarity threshold (`0.20`). |
| **Missing Fallback Details** | Generic static message without actionable options. | Added helpful fallback message with top-3 closest suggested questions and official helpdesk contacts. |

---

## 🚀 Installation & Setup Instructions

### 1. Open Terminal in VS Code
Open the project directory in VS Code:
```bash
cd "C:\Users\NIHARIKA YADAV\.gemini\antigravity-ide\scratch\college_faq_chatbot"
```
*(Or your Downloads folder if running from there)*

### 2. (Optional) Create and Activate Virtual Environment
```bash
# Windows PowerShell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Download Required NLTK Corpora (One-time)
```bash
python -c "import nltk; nltk.download('punkt'); nltk.download('punkt_tab'); nltk.download('stopwords'); nltk.download('wordnet'); nltk.download('omw-1.4')"
```

---

## ▶️ Running the Application

Start the Flask server:
```bash
python app.py
```

Open your browser and navigate to:
```
http://127.0.0.1:5000
```

---

## 🧪 Running Automated Tests

Run the complete test suite to verify all NLP functions and Flask endpoints:
```bash
python -m unittest test_chatbot.py -v
```
All **18 automated unit and integration tests** will execute and report `OK`.

---

## 🌐 API Reference

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `/` | `GET` | Main interactive web application |
| `/api/chat` | `POST` | Send question (`{"question": "..."}`), returns NLP match, confidence & suggestions |
| `/api/faqs` | `GET` | List all FAQs or filter by category (`?category=Admissions`) |
| `/api/categories` | `GET` | List all 8 categories with question counts |
| `/api/suggestions` | `GET` | Retrieve curated popular questions |
| `/api/health` | `GET` | Service status, total FAQ count, and threshold info |
