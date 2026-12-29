import os
import re
import sqlite3
import tempfile
import time
import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from google import genai

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)
MODEL_NAME = "gemini-3.5-flash-lite"

st.set_page_config(
    page_title="QueryLens • AI Data Analyst",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Custom CSS ---
st.markdown(
    """
    <style>
    .metric-card {
        background: rgba(128, 128, 128, 0.08);
        border: 1px solid rgba(128, 128, 128, 0.2);
        border-radius: 12px;
        padding: 14px 18px;
        text-align: center;
    }
    .metric-value {
        font-size: 1.7rem;
        font-weight: 700;
        margin: 2px 0;
    }
    .metric-label {
        font-size: 0.85rem;
        opacity: 0.75;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

DEFAULT_DB = "expenses.db"
MAX_ROWS = 500
BLOCKED_KEYWORDS = [
    "DROP", "DELETE", "UPDATE", "INSERT", "ALTER",
    "ATTACH", "DETACH", "PRAGMA", "CREATE", "REPLACE", "TRUNCATE", "VACUUM"
]

if "history" not in st.session_state:
    st.session_state["history"] = []


def validate_and_sanitize_sql(sql: str) -> str:
    cleaned = sql.strip().replace("```sql", "").replace("```", "").strip()
    # Remove single trailing semicolon
    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()
    # Block multiple statements
    if ";" in cleaned:
        raise ValueError("Security Alert: Multiple SQL statements allowed nahi hain!")
    # Must start with SELECT or WITH (for CTEs/JOINs)
    if not re.match(r"^(SELECT|WITH)\b", cleaned, flags=re.IGNORECASE):
        raise ValueError("Security Alert: Sirf SELECT queries allowed hain!")
    # Block dangerous keywords
    for kw in BLOCKED_KEYWORDS:
        if re.search(rf"\b{kw}\b", cleaned, flags=re.IGNORECASE):
            raise ValueError(f"Security Alert: '{kw}' keyword allowed nahi hai!")
    # Enforce row limit if not present
    if not re.search(r"\bLIMIT\s+\d+\b", cleaned, flags=re.IGNORECASE):
        cleaned = f"{cleaned} LIMIT {MAX_ROWS}"
    return cleaned


def execute_safe_sql(db_path: str, sql_query: str):
    safe_sql = validate_and_sanitize_sql(sql_query)
    start = time.perf_counter()
    conn = sqlite3.connect(db_path, timeout=5.0)
    try:
        df = pd.read_sql_query(safe_sql, conn)
    finally:
        conn.close()
    exec_ms = round((time.perf_counter() - start) * 1000, 1)
    return safe_sql, df, exec_ms


def load_db_from_upload(uploaded_file):
    suffix = os.path.splitext(uploaded_file.name)[1].lower()
    if suffix == ".db":
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        tmp.write(uploaded_file.getvalue())
        tmp.close()
        return tmp.name
    elif suffix == ".csv":
        df = pd.read_csv(uploaded_file)
        df.columns = [c.strip().replace(" ", "_").replace("-", "_") for c in df.columns]
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        tmp.close()
        conn = sqlite3.connect(tmp.name)
        table_name = os.path.splitext(uploaded_file.name)[0].strip().replace(" ", "_").replace("-", "_")
        df.to_sql(table_name, conn, index=False, if_exists="replace")
        conn.close()
        return tmp.name
    return DEFAULT_DB


def get_db_info(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
    tables = cursor.fetchall()
    schema = "\n".join([f"{sql};" for _, sql in tables if sql])
    total_rows = 0
    total_cols = 0
    for name, _ in tables:
        cursor.execute(f'SELECT COUNT(*) FROM "{name}"')
        total_rows += cursor.fetchone()[0]
        cursor.execute(f'PRAGMA table_info("{name}")')
        total_cols += len(cursor.fetchall())
    conn.close()
    return schema, len(tables), total_rows, total_cols


def generate_sql(question: str, schema: str, prev_context: dict = None) -> str:
    context_block = ""
    if prev_context:
        context_block = f"""
Previous Question: {prev_context.get('question', '')}
Previous SQL: {prev_context.get('sql', '')}
If the current question is a follow-up (e.g. "now filter by...", "sirf top 3 dikhao", "usme se..."), modify the previous SQL accordingly.
"""
    prompt = f"""
You are an expert SQLite developer. Convert the user's question (English or Hinglish) into a valid SQLite SELECT query.
Use JOINs properly if multiple tables are involved.
Database Schema:
{schema}
{context_block}
Rules:
1. Return ONLY the raw SQL query. No markdown, no explanations, no trailing semicolon.
2. Only generate SELECT (or WITH ... SELECT) queries.

User Question: {question}
"""
    response = client.models.generate_content(model=MODEL_NAME, contents=prompt)
    return response.text.strip()


def fix_sql(question: str, schema: str, bad_sql: str, error_msg: str) -> str:
    prompt = f"""
You are an expert SQLite developer. Fix the broken SQLite query below using the schema and error message.
Database Schema:
{schema}

User Question: {question}
Broken SQL: {bad_sql}
SQLite Error: {error_msg}

Rules:
1. Return ONLY the corrected raw SQL SELECT query. No markdown, no explanations, no trailing semicolon.
"""
    response = client.models.generate_content(model=MODEL_NAME, contents=prompt)
    return response.text.strip()


def generate_insight(question: str, df: pd.DataFrame) -> str:
    preview = df.head(15).to_string(index=False)
    prompt = f"""
You are a helpful AI data analyst. Give a crisp 1-2 sentence answer in natural Hinglish based on the query result below. Do not invent numbers.

User Question: {question}
Query Result (top rows):
{preview}
"""
    response = client.models.generate_content(model=MODEL_NAME, contents=prompt)
    return response.text.strip()


def suggest_chart_type(df: pd.DataFrame) -> str:
    first_col = str(df.columns[0]).lower()
    if any(k in first_col for k in ["date", "month", "year", "time", "day"]):
        return "Line"
    if len(df) <= 6:
        return "Pie"
    return "Bar"


def run_query_with_autofix(db_path: str, question: str, schema: str, prev_context: dict = None):
    raw_sql = generate_sql(question, schema, prev_context)
    auto_fixed = False

    for attempt in range(2):
        try:
            safe_sql, df, exec_ms = execute_safe_sql(db_path, raw_sql)
            return safe_sql, df, exec_ms, auto_fixed
        except ValueError:
            raise
        except Exception as e:
            if attempt == 0:
                raw_sql = fix_sql(question, schema, raw_sql, str(e))
                auto_fixed = True
            else:
                raise e


# --- Sidebar ---
with st.sidebar:
    st.title("⚙️ QueryLens Controls")
    uploaded_file = st.file_uploader(
        "Apna data upload karo (.csv ya .db)",
        type=["csv", "db"],
        help="Khali chhodne par default expenses.db use hoga.",
    )

    if uploaded_file:
        db_path = load_db_from_upload(uploaded_file)
        st.success(f"Loaded: **{uploaded_file.name}**")
    else:
        db_path = DEFAULT_DB
        st.info("Active DB: **expenses.db** (default)")

    schema, num_tables, num_rows, num_cols = get_db_info(db_path)

    with st.expander("📋 Database Schema dekho"):
        st.code(schema, language="sql")

    st.divider()
    use_followup = st.toggle("💬 Follow-up Context", value=True, help="Previous query ka context yaad rakhega.")

    st.subheader("⚡ Quick Questions")
    if uploaded_file:
        sample_qs = [
            "Is data ki pehli 5 rows dikhao",
            "Is table mein total kitne records hain?",
            "Saare numeric columns ka average batao",
        ]
    else:
        sample_qs = [
            "Kis category mein sabse zyada kharcha hua?",
            "Har category ka total kharcha dikhao",
            "Saare expenses amount ke descending order mein dikhao",
            "Total kharcha kitna hua?",
        ]
    for q in sample_qs:
        if st.button(q, key=f"sample_{q}", use_container_width=True):
            st.session_state["prefill_q"] = q

    if st.session_state["history"]:
        st.divider()
        st.subheader("🕒 Query History")
        for i, item in enumerate(reversed(st.session_state["history"][-5:])):
            label = item["question"][:32] + ("..." if len(item["question"]) > 32 else "")
            if st.button(f"↩️ {label}", key=f"hist_{i}", use_container_width=True):
                st.session_state["last_result"] = item
        if st.button("🗑️ Clear History", use_container_width=True):
            st.session_state["history"] = []
            st.session_state.pop("last_result", None)
            st.rerun()


# --- Main Header ---
st.title("🔍 QueryLens")
st.caption("Talk to any SQLite database or CSV in plain English or Hinglish • Now with Follow-up Chat & SQL Playground.")

# --- KPI Cards ---
c1, c2, c3 = st.columns(3)
with c1:
    st.markdown(f'<div class="metric-card"><div class="metric-label">Tables</div><div class="metric-value">{num_tables}</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="metric-card"><div class="metric-label">Total Rows</div><div class="metric-value">{num_rows}</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="metric-card"><div class="metric-label">Total Columns</div><div class="metric-value">{num_cols}</div></div>', unsafe_allow_html=True)

st.write("")

# --- Query Input ---
default_q = st.session_state.pop("prefill_q", "")
question = st.text_input(
    "Apna sawaal likho:",
    value=default_q,
    placeholder="Jaise: Har category ka total kharcha dikhao (ya pichhle result par follow-up poochho)",
    label_visibility="collapsed",
)
ask_clicked = st.button("Ask 🚀", type="primary")

if (ask_clicked or default_q) and question:
    with st.spinner("SQL generate aur securely execute ho raha hai..."):
        try:
            prev_ctx = st.session_state.get("last_result") if use_followup else None
            sql_query, df, exec_ms, auto_fixed = run_query_with_autofix(db_path, question, schema, prev_ctx)
            insight = generate_insight(question, df) if not df.empty else "Koi matching data nahi mila."

            result_obj = {
                "question": question,
                "sql": sql_query,
                "df": df,
                "insight": insight,
                "exec_ms": exec_ms,
                "auto_fixed": auto_fixed,
            }
            st.session_state["last_result"] = result_obj
            st.session_state["history"].append(result_obj)
        except Exception as e:
            st.error(f"Error: {e}")

# --- Display Results in Tabs ---
if "last_result" in st.session_state:
    res = st.session_state["last_result"]
    df = res["df"]

    if res.get("auto_fixed"):
        st.warning("🛠️ Pehli SQL query mein error aaya tha — AI ne usse automatically fix kar diya!")

    st.caption(f"⏱️ Execution time: **{res.get('exec_ms', 0)} ms** • Rows returned: **{len(df)}** (max limit: {MAX_ROWS})")

    tab1, tab2, tab3 = st.tabs(["💡 Insight & Table", "📊 Visual Chart", "🧪 SQL Playground"])

    with tab1:
        st.success(res["insight"])
        st.dataframe(df, use_container_width=True)
        csv_data = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Download CSV",
            data=csv_data,
            file_name="querylens_result.csv",
            mime="text/csv",
        )

    with tab2:
        if len(df.columns) >= 2 and len(df) > 0:
            numeric_cols = df.select_dtypes(include="number").columns.tolist()
            if numeric_cols:
                options = ["Bar", "Pie", "Line"]
                default_idx = options.index(suggest_chart_type(df))
                chart_type = st.radio(
                    "Chart type (auto-suggested):",
                    options,
                    index=default_idx,
                    horizontal=True,
                )
                x_col = df.columns[0]
                y_col = numeric_cols[0]
                if chart_type == "Bar":
                    fig = px.bar(df, x=x_col, y=y_col, text_auto=True, title=f"{y_col} by {x_col}")
                elif chart_type == "Pie":
                    fig = px.pie(df, names=x_col, values=y_col, title=f"{y_col} Share")
                else:
                    fig = px.line(df, x=x_col, y=y_col, markers=True, title=f"{y_col} Trend")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Is result mein koi numeric column nahi hai, isliye chart nahi ban sakta.")
        else:
            st.info("Chart ke liye kam se kam 2 columns aur 1 row chahiye.")

    with tab3:
        st.write("Generated SQL ko yahan se manually edit karke run kar sakte ho (security checks active rahenge):")
        edited_sql = st.text_area("SQL Editor", value=res["sql"], height=140, label_visibility="collapsed")
        if st.button("▶️ Run Edited SQL"):
            try:
                safe_sql, new_df, new_ms = execute_safe_sql(db_path, edited_sql)
                st.session_state["last_result"] = {
                    "question": f"[Edited SQL] {res['question']}",
                    "sql": safe_sql,
                    "df": new_df,
                    "insight": "Edited SQL successfully execute ho gayi!",
                    "exec_ms": new_ms,
                    "auto_fixed": False,
                }
                st.rerun()
            except Exception as e:
                st.error(f"SQL Error: {e}")