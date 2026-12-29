import io
import sqlite3
import tempfile
import pandas as pd
import pytest

from app import validate_and_sanitize_sql, execute_safe_sql, load_db_from_upload


def test_allows_select_and_adds_limit():
    sql = validate_and_sanitize_sql("SELECT * FROM expenses")
    assert sql.startswith("SELECT")
    assert "LIMIT 500" in sql


def test_allows_with_cte():
    sql = validate_and_sanitize_sql("WITH cte AS (SELECT 1 AS a) SELECT * FROM cte")
    assert sql.upper().startswith("WITH")
    assert "LIMIT 500" in sql


def test_keeps_existing_limit():
    sql = validate_and_sanitize_sql("SELECT * FROM expenses LIMIT 10")
    assert sql.endswith("LIMIT 10")
    assert "LIMIT 500" not in sql


def test_blocks_multiple_statements():
    with pytest.raises(ValueError, match="Multiple SQL statements"):
        validate_and_sanitize_sql("SELECT * FROM expenses; DROP TABLE expenses")


@pytest.mark.parametrize(
    "bad_query",
    [
        "DROP TABLE expenses",
        "DELETE FROM expenses WHERE id = 1",
        "UPDATE expenses SET amount = 0",
        "INSERT INTO expenses VALUES (1, 'Food', 100)",
        "PRAGMA table_info(expenses)",
        "ALTER TABLE expenses ADD COLUMN test TEXT",
    ],
)
def test_blocks_dangerous_keywords(bad_query):
    with pytest.raises(ValueError):
        validate_and_sanitize_sql(bad_query)


def test_execute_safe_sql_on_temp_db():
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
    tmp.close()
    conn = sqlite3.connect(tmp.name)
    conn.execute("CREATE TABLE items (name TEXT, price INTEGER)")
    conn.execute("INSERT INTO items VALUES ('Coffee', 120), ('Tea', 40)")
    conn.commit()
    conn.close()

    safe_sql, df, exec_ms = execute_safe_sql(tmp.name, "SELECT * FROM items")
    assert len(df) == 2
    assert exec_ms >= 0
    assert "LIMIT 500" in safe_sql


def test_csv_upload_sanitization():
    csv_bytes = b"Item Name,Total-Cost\nBook,250\nPen,20\n"
    fake_file = io.BytesIO(csv_bytes)
    fake_file.name = "my-sales data.csv"

    db_path = load_db_from_upload(fake_file)
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query("SELECT * FROM my_sales_data", conn)
    conn.close()

    assert list(df.columns) == ["Item_Name", "Total_Cost"]
    assert len(df) == 2