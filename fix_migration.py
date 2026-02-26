import sqlite3
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()
# Delete the migration record if it exists
cursor.execute("DELETE FROM django_migrations WHERE app='accounts' AND name='0002_auto_20251227_1939'")
# Create the table
cursor.execute("""
CREATE TABLE "accounts_activitylog" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "action" varchar(100) NOT NULL,
    "description" text NOT NULL,
    "ip_address" char(39) NULL,
    "user_agent" text NULL,
    "created_at" datetime NOT NULL,
    "action_type" varchar(20) NOT NULL,
    "user_id" integer NULL REFERENCES "auth_user" ("id") DEFERRABLE INITIALLY DEFERRED
)
""")
# Insert the migration record
cursor.execute("INSERT INTO django_migrations (app, name, applied) VALUES ('accounts', '0002_auto_20251227_1939', datetime('now'))")
conn.commit()
conn.close()
print("Fixed migration and created table")
