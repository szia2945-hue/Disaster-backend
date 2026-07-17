import sqlite3
conn = sqlite3.connect('instance/users.db')
cur = conn.cursor()
cur.execute("UPDATE user SET role='Admin' WHERE email='szia2945@gmail.com'")
conn.commit()
print("Rows updated:", cur.rowcount)
cur.execute("SELECT id, email, role FROM user")
for row in cur.fetchall():
    print(row)
conn.close()
