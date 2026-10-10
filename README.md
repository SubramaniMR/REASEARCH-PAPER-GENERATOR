# 🎓 ResearchGenie — Automatic IEEE Research Paper Generator (Stage 1)

**ResearchGenie** is a web application designed to automatically generate publication-grade, IEEE two-column formatted academic research paper drafts from user-selected subjects and topics.

---

## 🌟 Key Features

1. **Authentication & Session Security**:
   - Complete Signup & Login flow with bcrypt password hashing.
   - Client-side validation (matching passwords, email format check, username availability).
   - Session persistence via secure HTTP-only cookies (`/api/auth/me`).

2. **Extensible Multi-Discipline Subject Catalog**:
   - Built-in disciplines: *Computer Science*, *Management*, *Social Science*, *Kannada (ಕನ್ನಡ)*, *Commerce*, *Psychology*, *Environmental Science*, *Economics*.
   - Dynamic subject selection updates the watermark placeholder and interactive suggested topics pills.

3. **Core Feature: IEEE Format Generator (`POST /api/generate-paper`)**:
   - **All 10 IEEE Standard Sections**:
     1. Title (Academic styling)
     2. Author Names & Affiliations (Primary Author & Co-Author)
     3. Abstract (3–5 sentences)
     4. Keywords (4–6 indexed terms)
     5. `I. INTRODUCTION`
     6. `II. RELATED WORK / LITERATURE SURVEY`
     7. `III. PROPOSED METHODOLOGY`
     8. `IV. RESULTS AND DISCUSSION`
     9. `V. CONCLUSION`
     10. References (`[1]`, `[2]`, ... IEEE-numbered bibliographic citations)

4. **Dedicated Kannada Script Generation**:
   - When the user selects **Kannada** as the discipline, the entire manuscript (Title, Abstract, Keywords, Section Headings, Content, and References) is generated strictly in **Kannada script (ಕನ್ನಡ ಲಿಪಿ)** with appropriate academic vocabulary (`ಪೀಠಿಕೆ`, `ಸಾಹಿತ್ಯ ಸಮೀಕ್ಷೆ`, `ಪ್ರಸ್ತಾವಿತ ವಿಧಾನ`, `ಫಲಿತಾಂಶಗಳು ಮತ್ತು ಚರ್ಚೆ`, `ಉಪಸಂಹಾರ`, `ಉಲ್ಲೇಖಗಳು`).

5. **Academic Export Tools**:
   - 🖨️ **Print / Save as PDF**: Optimized `@media print` CSS for authentic two-column paper printouts.
   - 📋 **Copy Full Text**: Copies formatted academic markdown/text to the clipboard.
   - 📄 **Export LaTeX (.tex)**: Downloads standard `IEEEtran.cls` compatible `.tex` file ready for Overleaf / TeX compilation.

6. **External LLM & Offline Fallback Engine**:
   - Works immediately out of the box with the built-in IEEE research engine.
   - Supports plug-and-play LLM API keys (`GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GROQ_API_KEY`) via `.env`.

---

## 🚀 Quick Start Guide

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. (Optional) Configure API Keys
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Add your preferred LLM API key if desired.

### 3. Run the Server
```bash
python app.py
```
Open your browser and navigate to: **`http://127.0.0.1:5000`**

### 4. Run Automated Tests
```bash
python test_app.py
python test_e2e.py
```

---

## 🏗️ Project Architecture

```
Research paper generater/
├── app.py              # Flask server, session routing & REST endpoints
├── database.py         # SQLite connection, schema, bcrypt password hashing & auth
├── llm_service.py      # LLM connectors (Gemini/Anthropic/OpenAI/Groq), Kannada engine, and fallback
├── requirements.txt    # Python dependencies
├── .env.example        # Configuration template
├── templates/
│   └── index.html      # Single Page Application & IEEE paper layout
├── static/
│   ├── css/
│   │   └── style.css   # Dark glassmorphic studio UI & authentic IEEE paper CSS
│   └── js/
│       └── app.js      # Client controller: auth, suggestions, generator, and export logic
├── test_app.py         # Automated unit & integration tests
└── test_e2e.py         # Full live API & session flow test
```
