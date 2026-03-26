import sqlite3
from datetime import datetime

conn = sqlite3.connect("memory.db", check_same_thread=False)
c = conn.cursor()

c.execute("""CREATE TABLE IF NOT EXISTS user_memory (
    user_id INTEGER,
    message TEXT,
    timestamp TEXT
)""")

c.execute("""CREATE TABLE IF NOT EXISTS permanent_memory (
    user_id INTEGER,
    key TEXT,
    value TEXT,
    timestamp TEXT,
    UNIQUE(user_id, key)
)""")
conn.commit()

def add_memory(user_id: int, text: str):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT INTO user_memory VALUES (?, ?, ?)", (user_id, text, now))
    conn.commit()

def get_user_history(user_id: int, limit: int = 8):
    c.execute("SELECT message FROM user_memory WHERE user_id=? ORDER BY rowid DESC LIMIT ?", 
              (user_id, limit))
    return [r[0] for r in reversed(c.fetchall())]

def get_permanent_memory(user_id: int) -> dict:
    c.execute("SELECT key, value FROM permanent_memory WHERE user_id=?", (user_id,))
    return dict(c.fetchall())

def add_permanent_memory(user_id: int, key: str, value: str):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT OR REPLACE INTO permanent_memory VALUES (?, ?, ?, ?)", 
              (user_id, key, value, now))
    conn.commit()

def clear_user_memory(user_id: int):
    c.execute("DELETE FROM user_memory WHERE user_id=?", (user_id,))
    conn.commit()

def delete_permanent_key(user_id: int, key: str):
    c.execute("DELETE FROM permanent_memory WHERE user_id=? AND key=?", (user_id, key))
    conn.commit()