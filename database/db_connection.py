
import streamlit as st
import psycopg2
from psycopg2.extras import RealDictCursor


def get_connection():
    """
    Connect to Supabase PostgreSQL database.
    Returns dictionary-like rows, similar to sqlite3.Row.
    """

    try:
        database_url = st.secrets["database"]["url"]

        connection = psycopg2.connect(
            database_url,
            cursor_factory=RealDictCursor
        )

        return connection

    except Exception as e:
        print(f"Database connection failed: {e}")
        raise


def initialize_database():
    """Verify Supabase database connectivity."""

    conn = get_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT version()")
            result = cursor.fetchone()

            print("Supabase PostgreSQL initialized successfully.")
            print(result["version"])

    finally:
        conn.close()


def test_connection():
    """Test database connection and check players table."""

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                AND table_name = 'players'
            """)

            table = cursor.fetchone()

            if table:
                print("Supabase connected successfully!")
                print("Players table found.")
            else:
                print("Connected, but players table not found.")

    finally:
        connection.close()


if __name__ == "__main__":
    test_connection()
