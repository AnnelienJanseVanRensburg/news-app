from django.db import connection

cursor = connection.cursor()

print("=== news_newsletter columns ===")
cursor.execute("SHOW COLUMNS FROM news_newsletter")
print([r[0] for r in cursor.fetchall()])

print("\n=== news_publisher columns ===")
cursor.execute("SHOW COLUMNS FROM news_publisher")
print([r[0] for r in cursor.fetchall()])

print("\n=== news_publisher_editors columns ===")
cursor.execute("SHOW COLUMNS FROM news_publisher_editors")
print([r[0] for r in cursor.fetchall()])

print("\n=== news_publisher_journalists columns ===")
cursor.execute("SHOW COLUMNS FROM news_publisher_journalists")
print([r[0] for r in cursor.fetchall()])
