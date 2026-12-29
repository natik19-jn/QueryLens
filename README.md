# 🔍 QueryLens — AI Data Analyst

Talk to any SQLite database or CSV file in plain English or Hinglish. **QueryLens** converts your natural language questions into safe SQLite queries using Google Gemini, executes them with a self-healing auto-fix loop, and generates instant Hinglish insights, interactive Plotly charts, and an editable SQL Playground.

🌐 **Live Demo:** [querylens-natik.streamlit.app](https://querylens-natik.streamlit.app)

---

## ✨ Features
- **Natural Language to SQL (English & Hinglish):** Converts questions into SQLite `SELECT` / `WITH` queries (including multi-table `JOIN`s) powered by Gemini (`gemini-3.5-flash-lite`).
- **AI Follow-up Chat:** Maintains previous query context via a sidebar toggle so you can ask follow-up questions like *"ab sirf top 3 dikhao"*.
- **Strict SQL Security Validator:** Blocks multiple statements (`;`), dangerous keywords (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `PRAGMA`, etc.), enforces a `5.0s` timeout, and auto-applies `LIMIT 500`.
- **Self-Healing SQL Loop:** Automatically detects SQLite syntax/schema errors and retries with an AI-corrected query.
- **Editable SQL Playground:** Modify and re-run generated SQL queries directly in the UI with all safety checks active.
- **Dynamic CSV & DB Upload:** Upload custom `.csv` or `.db` files with automatic column sanitization and real-time schema discovery (`Tables`, `Total Rows`, `Total Columns`, execution time in `ms`).
- **AI Insights & Auto Charts:** Crisp Hinglish insights alongside auto-suggested Plotly charts (Bar, Pie, Line).
- **CSV Export & Query History:** Download results as CSV and revisit previous queries from the sidebar.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    A[User Question<br/>English / Hinglish] --> B[Streamlit UI<br/>app.py]
    U[Upload .csv / .db] --> C[Schema Parser &<br/>Column Sanitizer]
    C --> D[(SQLite Database)]
    B --> E[Gemini API<br/>Text-to-SQL + Follow-up]
    D -. Schema & Context .-> E
    E --> F{SQL Safety Validator<br/>SELECT/WITH + LIMIT 500}
    F -- Blocked --> B
    F -- Safe --> D
    D -- Error --> G[Self-Healing Auto-Fix<br/>Retry Loop]
    G --> F
    D -- DataFrame + ms --> H[AI Insight + Plotly Charts<br/>+ SQL Playground]
    H --> B
```

---

## 🛠️ Tech Stack
- **Frontend / App Framework:** Streamlit
- **LLM / GenAI:** Google GenAI SDK (`google-genai`, `gemini-3.5-flash-lite`)
- **Database:** SQLite
- **Data Processing & Visualization:** Pandas, Plotly
- **Testing & CI:** Pytest, GitHub Actions

---

## 🚀 Run Locally

1. **Clone the repository**
   ```bash
   git clone [https://github.com/natik19-jn/QueryLens.git](https://github.com/natik19-jn/QueryLens.git)
   cd QueryLens
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv venv
   venv\Scripts\activate   # Windows
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up your API key**
   Create a `.env` file in the root directory:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

5. **Run the app**
   ```bash
   streamlit run app.py
   ```

---

## 🧪 Run Tests

```bash
pip install pytest
pytest -v
```

Automated unit tests (SQL injection blocks, `LIMIT` enforcement, and CSV upload sanitization) also run on every push to `main` via **GitHub Actions CI**.