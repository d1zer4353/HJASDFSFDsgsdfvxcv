
import sqlite3

conn = sqlite3.connect("casino.db", check_same_thread=False)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS users(
    user_id INTEGER PRIMARY KEY,
    balance REAL DEFAULT 100,
    free_spins INTEGER DEFAULT 0
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS jackpot(
    id INTEGER PRIMARY KEY CHECK (id = 1),
    value REAL DEFAULT 100
)
""")

cur.execute("INSERT OR IGNORE INTO jackpot (id, value) VALUES (1, 100)")
conn.commit()

def ensure_user(user_id):
    cur.execute("SELECT user_id FROM users WHERE user_id=?", (user_id,))
    if cur.fetchone() is None:
        cur.execute("INSERT INTO users(user_id, balance, free_spins) VALUES (?, ?, ?)", (user_id, 100.0, 0))
        conn.commit()

def get_balance(user_id):
    ensure_user(user_id)
    cur.execute("SELECT balance FROM users WHERE user_id=?", (user_id,))
    return float(cur.fetchone()[0])

def change_balance(user_id, amount):
    ensure_user(user_id)
    cur.execute("UPDATE users SET balance = balance + ? WHERE user_id=?", (round(float(amount), 2), user_id))
    conn.commit()

def get_free_spins(user_id):
    ensure_user(user_id)
    cur.execute("SELECT free_spins FROM users WHERE user_id=?", (user_id,))
    return int(cur.fetchone()[0])

def add_free_spins(user_id, amount):
    ensure_user(user_id)
    cur.execute("UPDATE users SET free_spins = free_spins + ? WHERE user_id=?", (int(amount), user_id))
    conn.commit()

def consume_free_spin(user_id):
    ensure_user(user_id)
    cur.execute("UPDATE users SET free_spins = CASE WHEN free_spins > 0 THEN free_spins - 1 ELSE 0 END WHERE user_id=?", (user_id,))
    conn.commit()

def get_jackpot():
    cur.execute("SELECT value FROM jackpot WHERE id = 1")
    row = cur.fetchone()
    return round(float(row[0] if row else 100.0), 2)

def add_jackpot(amount):
    cur.execute("UPDATE jackpot SET value = value + ? WHERE id = 1", (round(float(amount), 2),))
    conn.commit()

def reset_jackpot():
    cur.execute("UPDATE jackpot SET value = 100 WHERE id = 1")
    conn.commit()
