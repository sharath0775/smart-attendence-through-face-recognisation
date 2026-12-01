import sqlite3
db = r'C:\Users\Sharath\Downloads\smart-attendance_1\smart-attendance\backend\attendance.db'
conn = sqlite3.connect(db)
tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
print('Tables:', tables)
for t in tables:
    count = conn.execute(f"SELECT COUNT(*) FROM {t[0]}").fetchone()[0]
    print(f"  {t[0]}: {count} rows")
conn.close()
print("DB OK")
