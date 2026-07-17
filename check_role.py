import sqlite3
conn = sqlite3.connect('instance/users.db')
cur = conn.cursor()
cur.execute('SELECT id, email, role FROM user')
for row in cur.fetchall():
    print(row)
conn.close()
