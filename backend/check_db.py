import sqlite3

conn = sqlite3.connect('../爆款复刻3s.db')
cursor = conn.cursor()

cursor.execute('PRAGMA table_info(templates)')
print('Templates columns:')
for row in cursor.fetchall():
    print(f'  {row[1]} ({row[2]})')

conn.close()
