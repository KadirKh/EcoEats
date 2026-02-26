import sqlite3
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()
cursor.execute("PRAGMA table_info(donor_foodlisting);")
columns = cursor.fetchall()
print("Columns in donor_foodlisting:")
for col in columns:
    print(f"- {col[1]} ({col[2]})")
conn.close()
