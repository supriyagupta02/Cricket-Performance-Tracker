
import streamlit as st

import sys
from pathlib import Path

# Get project root directory
PROJECT_ROOT = Path(__file__).resolve().parent

# Add project root to Python path
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db_connection import initialize_database

# Initialize database
initialize_database()

st.set_page_config(
    page_title="Cricket IQ",
    page_icon="🏏",
    layout="wide"
)

st.title("🏏 Cricket IQ")
st.subheader("AI-Powered Cricket Performance Tracker")

st.write(
    """
    Welcome to Cricket IQ!

    Track individual player performance, practice matches,
    batting statistics, bowling statistics and AI-powered insights.
    """
)

st.divider()

st.subheader("Application Modules")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Module 1", "Player Profiles")

with col2:
    st.metric("Module 2", "Coming Soon")

with col3:
    st.metric("Module 3", "Coming Soon")

st.info(
    "Start by opening Player Profile from the sidebar."
)
