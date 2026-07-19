"""
One-time recovery script: restores Admin login access.

- If the account already exists, it's promoted to Admin and its
  password is reset to the value below.
- If it doesn't exist, a fresh Admin account is created with that
  email/password.

Run this from your project root (same folder as app.py):
    python admin.py

Change EMAIL / NEW_PASSWORD below if you want a different login.
"""
import sqlite3
from datetime import datetime, UTC
from werkzeug.security import generate_password_hash

EMAIL = 'szia2945@gmail.com'
NEW_PASSWORD = 'Admin@12345'   # change this after logging in

conn = sqlite3.connect('instance/users.db')
cur = conn.cursor()
cur.execute('SELECT id FROM user WHERE email=?', (EMAIL,))
row = cur.fetchone()

pw_hash = generate_password_hash(NEW_PASSWORD)

if row:
    cur.execute(
        'UPDATE user SET role=?, password_hash=?, active=1 WHERE email=?',
        ('Admin', pw_hash, EMAIL)
    )
    print('Existing account updated -> Admin, password reset.')
else:
    cur.execute(
        'INSERT INTO user (name, email, password_hash, role, active, created_at) VALUES (?,?,?,?,1,?)',
        ('Saqib Zia', EMAIL, pw_hash, 'Admin', datetime.now(UTC))
    )
    print('New Admin account created.')

conn.commit()

print()
print('All accounts now:')
cur.execute('SELECT id, name, email, role, active FROM user')
for r in cur.fetchall():
    print(' ', r)
conn.close()

print()
print('=' * 40)
print('LOGIN WITH:')
print('  Email:   ', EMAIL)
print('  Password:', NEW_PASSWORD)
print('=' * 40)