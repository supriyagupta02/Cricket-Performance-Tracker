
import sqlite3
import os




def get_connection():

    print("================================")
    print("DATABASE CONNECTION DETAILS")
    print("Database Path:", DB_PATH)
    print("Database Exists:", DB_PATH.exists())
    print("================================")

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at: {DB_PATH}"
        )

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    return connection

print("Starting Database Connection Test...")

DB_PATH = "database/Player_Performance_tracker.db"

print("Current Working Directory:", os.getcwd())
print("Checking Database:", os.path.abspath(DB_PATH))
print("Database Exists:", os.path.exists(DB_PATH))

try:
    conn = sqlite3.connect(DB_PATH)

    print("Database Connection Successful!")

    cursor = conn.cursor()

    cursor.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type='table'
        ORDER BY name
    """)

    tables = cursor.fetchall()

    print("\nDatabase Name:", os.path.basename(DB_PATH))
    print("Database Path:", os.path.abspath(DB_PATH))

    print("\nAvailable Tables:")

    for table in tables:
        print("-", table[0])

    conn.close()

except sqlite3.Error as e:
    print("Database Error:", e)

print("\nTest Completed!")
