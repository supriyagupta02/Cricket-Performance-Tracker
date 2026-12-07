import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# -------------------------------------------------------------------
# Page configuration
# -------------------------------------------------------------------
st.set_page_config(
    page_title="Cricket IQ | Admin Dashboard",
    page_icon="🏏",
    layout="wide",
    initial_sidebar_state="expanded",
)

dashboard = st.Page(
    "dashboard.py",
    title="Dashboard",
    icon="🏠",
    default=True
)

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db_connection import get_connection, initialize_database


# -------------------------------------------------------------------
# Styling
# -------------------------------------------------------------------
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.8rem;
            padding-bottom: 2.5rem;
            max-width: 1500px;
        }
        .hero {
            background: linear-gradient(115deg, #f4f8ff 0%, #eef8f2 100%);
            border: 1px solid #e3ebf4;
            border-radius: 18px;
            padding: 25px 30px;
            margin-bottom: 22px;
        }
        .hero-kicker {
            color: #28724c;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            margin-bottom: 7px;
        }
        .hero-title {
            color: #172b4d;
            font-size: 2rem;
            font-weight: 750;
            line-height: 1.2;
            margin: 0;
        }
        .hero-copy {
            color: #52637a;
            font-size: 1rem;
            margin-top: 9px;
            margin-bottom: 0;
        }
        div[data-testid="stMetric"] {
            background: #ffffff;
            border: 1px solid #e7edf3;
            border-radius: 14px;
            padding: 15px 17px;
            box-shadow: 0 2px 8px rgba(20, 40, 70, 0.035);
        }
        div[data-testid="stMetricLabel"] p {
            color: #617187;
            font-weight: 600;
        }
        div[data-testid="stMetricValue"] {
            color: #172b4d;
        }
        .section-note {
            color: #6b7788;
            font-size: 0.88rem;
            margin-top: -8px;
        }
        .insight-card {
            background: #f7f9fc;
            border: 1px solid #e6edf5;
            border-radius: 13px;
            padding: 16px 18px;
            min-height: 118px;
        }
        .insight-title {
            color: #213b5b;
            font-weight: 700;
            margin-bottom: 6px;
        }
        .insight-copy {
            color: #5d6b7c;
            font-size: 0.9rem;
        }
        [data-testid="stDataFrame"] {
            border: 1px solid #e7edf3;
            border-radius: 10px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# -------------------------------------------------------------------
# Data access – uses the existing Supabase connection
# -------------------------------------------------------------------
@st.cache_data(ttl=60, show_spinner=False)
def load_dashboard_data():
    """Load admin dashboard summaries from the existing PostgreSQL schema."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # Player table/column names follow the existing player_service.py.
            cur.execute(
                """
                SELECT
                    COUNT(*) AS total_players,
                    COUNT(*) FILTER (
                        WHERE COALESCE(isactive, TRUE) = TRUE
                    ) AS active_players
                FROM public.players
                """
            )
            player_counts = dict(cur.fetchone())

            cur.execute(
                """
                SELECT
                    player_id,
                    player_name,
                    batting_style,
                    bowling_style,
                    bowling_arm
                FROM public.players
                WHERE COALESCE(isactive, TRUE) = TRUE
                ORDER BY player_name
                """
            )
            players = [dict(row) for row in cur.fetchall()]

            # Practice-session fields and grounds join follow the supplied
            # practice_session_service.py. The query uses PostgreSQL syntax.
            cur.execute(
                """
                SELECT
                    COUNT(*) AS total_sessions,
                    COUNT(*) FILTER (
                        WHERE session_date = CURRENT_DATE
                    ) AS sessions_today
                FROM public.practice_sessions
                WHERE COALESCE(isactive, TRUE) = TRUE
                """
            )
            session_counts = dict(cur.fetchone())

            cur.execute(
                """
                SELECT
                    ps.session_id,
                    ps.session_name,
                    ps.player_id,
                    p.player_name,
                    ps.session_date,
                    ps.start_time,
                    ps.practice_type,
                    g.ground_name
                FROM public.practice_sessions ps
                LEFT JOIN public.players p
                    ON p.player_id = ps.player_id
                LEFT JOIN public.grounds g
                    ON g.ground_id = ps.ground_id
                WHERE COALESCE(ps.isactive, TRUE) = TRUE
                ORDER BY ps.session_date DESC NULLS LAST,
                         ps.start_time DESC NULLS LAST
                LIMIT 8
                """
            )
            recent_sessions = [dict(row) for row in cur.fetchall()]

            cur.execute(
                """
                SELECT
                    COALESCE(NULLIF(TRIM(practice_type), ''), 'Unspecified')
                        AS practice_type,
                    COUNT(*) AS session_count
                FROM public.practice_sessions
                WHERE COALESCE(isactive, TRUE) = TRUE
                GROUP BY COALESCE(NULLIF(TRIM(practice_type), ''), 'Unspecified')
                ORDER BY session_count DESC
                """
            )
            practice_types = [dict(row) for row in cur.fetchall()]

            cur.execute(
                """
                SELECT
                    DATE_TRUNC('month', session_date)::date AS month_start,
                    COUNT(*) AS session_count
                FROM public.practice_sessions
                WHERE COALESCE(isactive, TRUE) = TRUE
                  AND session_date IS NOT NULL
                  AND session_date >= CURRENT_DATE - INTERVAL '5 months'
                GROUP BY DATE_TRUNC('month', session_date)
                ORDER BY month_start
                """
            )
            monthly_sessions = [dict(row) for row in cur.fetchall()]

        return {
            "player_counts": player_counts,
            "players": players,
            "session_counts": session_counts,
            "recent_sessions": recent_sessions,
            "practice_types": practice_types,
            "monthly_sessions": monthly_sessions,
        }
    finally:
        conn.close()


def format_date(value):
    if value is None:
        return "—"
    try:
        return pd.to_datetime(value).strftime("%d %b %Y")
    except Exception:
        return str(value)


# -------------------------------------------------------------------
# Header
# -------------------------------------------------------------------
st.markdown(
    """
    <div class="hero">
        <div class="hero-kicker">Cricket IQ · Admin Control Center</div>
        <p class="hero-title">🏏 Your Cricket Performance Hub</p>
        <p class="hero-copy">
            Manage your player roster, monitor practice activity and get a
            clear view of cricket development across all registered players.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Keep database verification visible and non-blocking if Supabase is down.git branch
try:
    initialize_database()
    dashboard = load_dashboard_data()
except Exception as exc:
    st.error(
        "Unable to load the Admin Dashboard from Supabase. "
        "Please verify your database connection and table structure."
    )
    with st.expander("Technical details"):
        st.code(str(exc))
    st.stop()


player_counts = dashboard["player_counts"]
session_counts = dashboard["session_counts"]
players = dashboard["players"]
recent_sessions = dashboard["recent_sessions"]
practice_types = dashboard["practice_types"]
monthly_sessions = dashboard["monthly_sessions"]

# -------------------------------------------------------------------
# KPI overview
# -------------------------------------------------------------------
st.subheader("Dashboard Overview")
st.markdown(
    '<p class="section-note">A snapshot of registered players and recorded practice activity.</p>',
    unsafe_allow_html=True,
)

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.metric("Total Players", f'{player_counts["total_players"]:,}', help="Includes active and inactive player records.")
with k2:
    st.metric("Active Players", f'{player_counts["active_players"]:,}')
with k3:
    st.metric("Practice Sessions", f'{session_counts["total_sessions"]:,}')
with k4:
    st.metric("Sessions Today", f'{session_counts["sessions_today"]:,}')

st.caption(
    "Match totals and detailed batting/bowling metrics will be added when "
    "the corresponding match and performance data tables are connected."
)

st.divider()

# -------------------------------------------------------------------
# Player directory
# -------------------------------------------------------------------
left, right = st.columns([1.25, 1])

with left:
    st.subheader("Player Directory")
    st.markdown(
        '<p class="section-note">Active players registered in Cricket IQ.</p>',
        unsafe_allow_html=True,
    )

    if players:
        player_df = pd.DataFrame(players)

        def player_role(row):
            batting = row.get("batting_style") or ""
            bowling = row.get("bowling_style") or ""
            if batting and bowling:
                return "All-rounder"
            if bowling:
                return "Bowler"
            if batting:
                return "Batter"
            return "Not specified"

        directory_df = pd.DataFrame(
            {
                "Player": [p.get("player_name", "—") for p in players],
                "Playing Role": [player_role(p) for p in players],
                "Batting Style": [p.get("batting_style") or "—" for p in players],
                "Bowling Style": [p.get("bowling_style") or "—" for p in players],
            }
        )
        st.dataframe(
            directory_df,
            use_container_width=True,
            hide_index=True,
            height=min(360, 
                38 * (len(directory_df) + 1) + 8
            ),
        )
        st.caption("To add, edit or deactivate players, use Player Profile in the sidebar.")
    else:
        st.info("No active players found yet. Add your first player from Player Profile in the sidebar.")

# -------------------------------------------------------------------
# Practice analytics
# -------------------------------------------------------------------
with right:
    st.subheader("Practice Breakdown")
    st.markdown(
        '<p class="section-note">Distribution of recorded sessions by practice type.</p>',
        unsafe_allow_html=True,
    )

    if practice_types:
        type_df = pd.DataFrame(practice_types)
        type_df["session_count"] = pd.to_numeric(type_df["session_count"])
        type_df = type_df.set_index("practice_type")
        st.bar_chart(type_df, y="session_count", height=285)
    else:
        st.info("Practice type analytics will appear after practice sessions are recorded.")

st.divider()

# -------------------------------------------------------------------
# Monthly activity and recent sessions
# -------------------------------------------------------------------
activity_col, recent_col = st.columns([1, 1.35])

with activity_col:
    st.subheader("Practice Activity")
    st.markdown(
        '<p class="section-note">Sessions recorded over the last six calendar months.</p>',
        unsafe_allow_html=True,
    )
    if monthly_sessions:
        monthly_df = pd.DataFrame(monthly_sessions)
        monthly_df["month_start"] = pd.to_datetime(monthly_df["month_start"])
        monthly_df["session_count"] = pd.to_numeric(monthly_df["session_count"])
        monthly_df["Month"] = monthly_df["month_start"].dt.strftime("%b %Y")
        monthly_df = monthly_df.set_index("Month")[["session_count"]]
        monthly_df = monthly_df.rename(columns={"session_count": "Sessions"})
        st.line_chart(monthly_df, height=280)
    else:
        st.info("Monthly activity will appear when practice sessions are available.")

with recent_col:
    st.subheader("Recent Practice Sessions")
    st.markdown(
        '<p class="section-note">The latest recorded sessions across all active players.</p>',
        unsafe_allow_html=True,
    )
    if recent_sessions:
        recent_df = pd.DataFrame(
            [
                {
                    "Date": format_date(row.get("session_date")),
                    "Session": row.get("session_name") or "—",
                    "Player": row.get("player_name") or "Unknown player",
                    "Type": row.get("practice_type") or "—",
                    "Ground": row.get("ground_name") or "—",
                }
                for row in recent_sessions
            ]
        )
        st.dataframe(
            recent_df,
            use_container_width=True,
            hide_index=True,
            height=280,
        )
    else:
        st.info("No practice sessions have been recorded yet.")

st.divider()

# -------------------------------------------------------------------
# Performance and AI roadmap placeholders – no unsupported statistics
# -------------------------------------------------------------------
st.subheader("Performance & AI Insights")
st.markdown(
    '<p class="section-note">These insights will be enabled as delivery-level batting, bowling and match records are connected.</p>',
    unsafe_allow_html=True,
)

insight1, insight2, insight3 = st.columns(3)
with insight1:
    st.markdown(
        """
        <div class="insight-card">
            <div class="insight-title">🏏 Batting Analytics</div>
            <div class="insight-copy">
                Compare runs, balls faced, boundaries and strike-rate trends
                across players once batting records are available.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with insight2:
    st.markdown(
        """
        <div class="insight-card">
            <div class="insight-title">🎯 Bowling Analytics</div>
            <div class="insight-copy">
                Track wickets, runs conceded, economy, accuracy and bowling
                consistency from recorded deliveries.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with insight3:
    st.markdown(
        """
        <div class="insight-card">
            <div class="insight-title">🧠 AI Cricket Coach</div>
            <div class="insight-copy">
                Generate evidence-based player observations and training
                recommendations from accumulated performance history.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.divider()
st.caption(
    "Cricket IQ Admin Dashboard · Data refreshes automatically when the page is rerun. "
    "Use the sidebar to manage player profiles and practice records."
)
