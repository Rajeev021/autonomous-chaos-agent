import sqlite3
import time

class StateStore:
    def __init__(self, db_path: str = "memory/mission_logs.db"):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS action_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                module TEXT,
                action TEXT,
                approved INTEGER,
                latency_ms REAL,
                outcome TEXT
            )
        """)
        self.conn.commit()
        self.consecutive_failures = 0
        self.recent_failures = []

    def log_decision(self, module: str, action: str, approved: bool, latency_ms: float, outcome: str):
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        self.conn.execute(
            "INSERT INTO action_logs (timestamp, module, action, approved, latency_ms, outcome) VALUES (?, ?, ?, ?, ?, ?)",
            (ts, module, action, int(approved), round(latency_ms, 2), outcome),
        )
        self.conn.commit()

    def record_failure(self, action: str, reason: str):
        self.consecutive_failures += 1
        self.recent_failures.append({"action": action, "reason": reason, "time": time.strftime("%H:%M:%S")})
        if len(self.recent_failures) > 5:
            self.recent_failures.pop(0)

    def reset_failures(self):
        self.consecutive_failures = 0
        self.recent_failures.clear()
