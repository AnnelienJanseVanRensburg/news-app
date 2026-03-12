from django.db import connection

cursor = connection.cursor()

print("=== news_customuser columns ===")
cursor.execute("SHOW COLUMNS FROM news_customuser")
print([r[0] for r in cursor.fetchall()])

print("\n=== tables with 'subscribed' ===")
cursor.execute("SHOW TABLES")
all_tables = [r[0] for r in cursor.fetchall()]
print([t for t in all_tables if "subscribed" in t])

print("\n=== tables with 'publisher' ===")
print([t for t in all_tables if "publisher" in t])

print("\n=== all news_ tables ===")
print([t for t in all_tables if t.startswith("news_")])
