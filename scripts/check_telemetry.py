mkdir -p scripts && cat << 'EOF' > scripts/check_telemetry.py
import sqlite3
import os

DB_PATH = "memory/mission_logs.db"

def summarize():
    if not os.path.exists(DB_PATH):
        print("No telemetry found. Run 'python main.py' first.")
        return

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    total = cur.execute("SELECT COUNT(*) FROM action_logs").fetchone()[0]
    if total == 0:
        print("Telemetry table is empty.")
        return

    print("\n=== AUTONOMY MISSION TELEMETRY SUMMARY ===")
    print(f"Total Decisions Logged: {total}\n")

    rows = cur.execute("""
        SELECT module, action, approved, COUNT(*), ROUND(AVG(latency_ms), 1)
        FROM action_logs
        GROUP BY module, action, approved
    """).fetchall()

    print(f"{'MODULE':<15} {'ACTION':<15} {'APPROVED':<10} {'COUNT':<8} {'AVG LATENCY (ms)'}")
    print("-" * 68)
    for mod, act, app, cnt, lat in rows:
        print(f"{mod:<15} {act:<15} {str(bool(app)):<10} {cnt:<8} {lat}")
    print()

if __name__ == "__main__":
    summarize()
EOF
