# データベースの中身を表示するだけのファイル(書きかえはしない)
# 使い方:ターミナルで  python show_db.py
import sqlite3

conn = sqlite3.connect("instance/journal.db")

for table in ["entries", "resets", "teachings", "advices"]:
    print(f"===== {table} =====")
    rows = conn.execute(f"SELECT * FROM {table}").fetchall()
    for row in rows:
        print(row)
    print()

conn.close()