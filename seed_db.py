import sqlite3

conn = sqlite3.connect("expenses.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT,
    category TEXT,
    amount REAL,
    note TEXT
)
""")

sample_data = [
    ("2026-12-01", "Food", 250, "Canteen lunch"),
    ("2026-12-03", "Travel", 120, "Auto to college"),
    ("2026-12-05", "Food", 450, "Swiggy dinner"),
    ("2026-12-08", "Shopping", 1200, "T-shirt"),
    ("2026-12-10", "Bills", 500, "Mobile recharge"),
    ("2026-12-15", "Food", 300, "Coffee and snacks"),
    ("2026-12-20", "Travel", 600, "Bus ticket home"),
    ("2026-12-25", "Shopping", 850, "Headphones cover"),
]

cursor.executemany(
    "INSERT INTO expenses (date, category, amount, note) VALUES (?, ?, ?, ?)",
    sample_data,
)
conn.commit()
conn.close()
print("Database ready: expenses.db")