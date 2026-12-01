
import sqlite3
from pathlib import Path

# Get project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Existing SQLite database path
DB_PATH = BASE_DIR / "database" / "Player_Performance_tracker.db"


def get_connection():
    """Connect to existing SQLite database."""

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at: {DB_PATH}"
        )

    connection = sqlite3.connect(DB_PATH)

    # Return rows as dictionary-like objects
    connection.row_factory = sqlite3.Row

    return connection

def initialize_database():
    """Initialize the database connection."""
    conn = get_connection()
    conn.close()
    print("Database initialized successfully.")

'''
    def test_connection():
    """Test database connection and check players table."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'players'
        """)

        table = cursor.fetchone()

        if table:
            print("Database connected successfully!")
            print("Players table found.")
        else:
            print("Database connected, but players table not found.")

    finally:
        connection.close()


if __name__ == "__main__":
    test_connection()    


'''
