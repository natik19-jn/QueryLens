# 🔍 QueryLens — AI Data Analyst

Talk to any SQLite database or CSV file in plain English or Hinglish. **QueryLens** converts your natural language questions into SQLite queries using Google Gemini, executes them safely with a self-healing auto-fix loop, and generates instant insights and interactive visualizations.

🌐 **Live Demo:** [querylens-natik.streamlit.app](https://querylens-natik.streamlit.app)

---

## ✨ Features
- **Natural Language to SQL (English & Hinglish):** Ask questions naturally and get accurate SQLite `SELECT` queries powered by Gemini (`gemini-3.5-flash-lite`).
- **Self-Healing SQL Loop:** Automatically detects SQLite syntax/schema errors and retries with an AI-corrected query on the second attempt.
- **Dynamic CSV & DB Upload:** Upload your own `.csv` or `.db` files directly from the sidebar, or explore the default `expenses.db` dataset.
- **Real-Time Schema Discovery:** Automatically reads tables, row counts, column counts, and SQL schemas.
- **AI Insights & Auto Charts:** Crisp Hinglish insights alongside interactive Plotly visualizations (Bar, Pie, Line).
- **CSV Export & Query History:** Download query results as CSV and revisit previous queries from the sidebar.
- **Read-Only Safety:** Strictly allows `SELECT` queries (blocks `DROP`, `DELETE`, `UPDATE`, `INSERT`).

---

## 🛠️ Tech Stack
- **Frontend / App Framework:** Streamlit
- **LLM / GenAI:** Google GenAI SDK (`google-genai`, `gemini-3.5-flash-lite`)
- **Database:** SQLite
- **Data Processing & Visualization:** Pandas, Plotly

---

## 🚀 Run Locally

1. **Clone the repository**
   ```bash
   git clone [https://github.com/natik19-jn/QueryLens.git](https://github.com/natik19-jn/QueryLens.git)
   cd QueryLens
