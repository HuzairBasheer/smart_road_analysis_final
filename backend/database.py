"""SQLite database: users + upload history. No external DB server needed."""
import sqlite3
import os
import bcrypt
import time

DB_PATH = os.path.join(os.path.dirname(__file__), "app.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        created_at REAL NOT NULL
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS uploads (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        upload_type TEXT NOT NULL,
        filename TEXT,
        result_json TEXT NOT NULL,
        created_at REAL NOT NULL
    )""")
    conn.commit()
    conn.close()


def create_user(username, password):
    conn = get_conn()
    pw_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    try:
        conn.execute("INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
                     (username, pw_hash, time.time()))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def verify_user(username, password):
    conn = get_conn()
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    if row and bcrypt.checkpw(password.encode(), row["password_hash"].encode()):
        return row["id"]
    return None


def save_upload(user_id, upload_type, filename, result_json):
    conn = get_conn()
    cur = conn.execute("INSERT INTO uploads (user_id, upload_type, filename, result_json, created_at) VALUES (?, ?, ?, ?, ?)",
                 (user_id, upload_type, filename, result_json, time.time()))
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id


def get_history(user_id):
    conn = get_conn()
    rows = conn.execute("SELECT * FROM uploads WHERE user_id = ? ORDER BY created_at DESC", (user_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]
