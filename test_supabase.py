import psycopg2
import streamlit as st

def test_connection():

    try:
        conn = psycopg2.connect(
            st.secrets["database"]["url"]
        )

        cursor = conn.cursor()

        cursor.execute("SELECT version();")

        result = cursor.fetchone()

        print("Supabase connected successfully!")
        print(result[0])

        cursor.close()
        conn.close()

    except Exception as e:
        print("Connection failed:", e)


if __name__ == "__main__":
    test_connection()