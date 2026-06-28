import sqlite3
from datetime import datetime, date
from typing import Optional, List, Dict
import pytz

TIMEZONE = pytz.timezone("Europe/Kiev")
DB_PATH = "bot_data.db"


class Database:
    def get_conn(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        c = self.get_conn()
        c.execute("""CREATE TABLE IF NOT EXISTS users (
            user_id     INTEGER PRIMARY KEY,
            name        TEXT NOT NULL,
            role        TEXT NOT NULL DEFAULT 'worker',
            boss_id     INTEGER,
            created_at  TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS tasks (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            boss_id       INTEGER NOT NULL,
            worker_id     INTEGER NOT NULL,
            service       TEXT NOT NULL,
            task_datetime TEXT NOT NULL,
            created_at    TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS worker_slots (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            boss_id  INTEGER NOT NULL,
            name     TEXT NOT NULL,
            used     INTEGER DEFAULT 0
        )""")
        c.commit(); c.close()

    # ── USERS ──────────────────────────────────────────
    def register_user(self, user_id, name, role):
        c = self.get_conn()
        c.execute("INSERT OR REPLACE INTO users (user_id, name, role) VALUES (?,?,?)", (user_id, name, role))
        c.commit(); c.close()

    def get_user(self, user_id) -> Optional[Dict]:
        c = self.get_conn()
        r = c.execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()
        c.close(); return dict(r) if r else None

    def link_worker_to_boss(self, worker_id, boss_id):
        c = self.get_conn()
        c.execute("UPDATE users SET boss_id=? WHERE user_id=?", (boss_id, worker_id))
        c.commit(); c.close()

    def get_boss_workers(self, boss_id) -> List[Dict]:
        c = self.get_conn()
        rows = c.execute("SELECT * FROM users WHERE boss_id=? AND role='worker'", (boss_id,)).fetchall()
        c.close(); return [dict(r) for r in rows]

    # ── SLOTS ──────────────────────────────────────────
    def add_worker_slot(self, boss_id, name) -> int:
        c = self.get_conn()
        cur = c.execute("INSERT INTO worker_slots (boss_id, name) VALUES (?,?)", (boss_id, name))
        sid = cur.lastrowid; c.commit(); c.close(); return sid

    def get_slot(self, slot_id) -> Optional[Dict]:
        c = self.get_conn()
        r = c.execute("SELECT * FROM worker_slots WHERE id=?", (slot_id,)).fetchone()
        c.close(); return dict(r) if r else None

    def use_slot(self, slot_id):
        c = self.get_conn()
        c.execute("UPDATE worker_slots SET used=1 WHERE id=?", (slot_id,))
        c.commit(); c.close()

    # ── TASKS ──────────────────────────────────────────
    def add_task(self, boss_id, worker_id, service, task_datetime) -> int:
        c = self.get_conn()
        dt_str = task_datetime.isoformat() if hasattr(task_datetime, "isoformat") else str(task_datetime)
        cur = c.execute(
            "INSERT INTO tasks (boss_id,worker_id,service,task_datetime) VALUES (?,?,?,?)",
            (boss_id, worker_id, service, dt_str)
        )
        tid = cur.lastrowid; c.commit(); c.close(); return tid

    def get_task(self, task_id) -> Optional[Dict]:
        c = self.get_conn()
        r = c.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        c.close(); return dict(r) if r else None

    def get_worker_tasks_for_date(self, worker_id, for_date: date) -> List[Dict]:
        c = self.get_conn()
        rows = c.execute(
            "SELECT * FROM tasks WHERE worker_id=? AND task_datetime LIKE ? ORDER BY task_datetime",
            (worker_id, f"{for_date.strftime('%Y-%m-%d')}%")
        ).fetchall()
        c.close(); return [dict(r) for r in rows]

    def get_all_worker_tasks(self, worker_id) -> List[Dict]:
        c = self.get_conn()
        rows = c.execute("SELECT * FROM tasks WHERE worker_id=? ORDER BY task_datetime", (worker_id,)).fetchall()
        c.close(); return [dict(r) for r in rows]

    def get_all_boss_tasks(self, boss_id) -> List[Dict]:
        c = self.get_conn()
        rows = c.execute("SELECT * FROM tasks WHERE boss_id=? ORDER BY task_datetime", (boss_id,)).fetchall()
        c.close(); return [dict(r) for r in rows]

    def get_future_tasks(self) -> List[Dict]:
        c = self.get_conn()
        now = datetime.now(TIMEZONE).isoformat()
        rows = c.execute("SELECT * FROM tasks WHERE task_datetime > ?", (now,)).fetchall()
        c.close(); return [dict(r) for r in rows]


db = Database()
