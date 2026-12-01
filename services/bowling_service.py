from database.db_connection import get_connection

def get_all_bowlers():
    """Fetch players who have bowling details."""

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT player_id, player_name
            FROM players
            WHERE bowling_style IS NOT NULL
            ORDER BY player_name
        """)

        return cursor.fetchall()

    finally:
        conn.close()


def get_all_Session():
    """Fetch available Session IDs."""

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT session_id,session_name
            FROM practice_sessions
            ORDER BY session_id DESC
        """)

        return cursor.fetchall()

    finally:
        conn.close()


def save_bowling_details(
    practice_id,
    bowler_id,
    overs_bowled,
    balls_bowled,
    runs_conceded,
    wickets,
    maiden_overs,
    wides,
    no_balls,
    byes,
    leg_byes
):
    """Insert or update bowling performance."""

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO bowling_details (
                practice_id,
                bowler_id,
                overs_bowled,
                balls_bowled,
                runs_conceded,
                wickets,
                maiden_overs,
                wides,
                no_balls,
                byes,
                leg_byes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(practice_id, bowler_id)
            DO UPDATE SET
                overs_bowled = excluded.overs_bowled,
                balls_bowled = excluded.balls_bowled,
                runs_conceded = excluded.runs_conceded,
                wickets = excluded.wickets,
                maiden_overs = excluded.maiden_overs,
                wides = excluded.wides,
                no_balls = excluded.no_balls,
                byes = excluded.byes,
                leg_byes = excluded.leg_byes
        """, (
            practice_id,
            bowler_id,
            overs_bowled,
            balls_bowled,
            runs_conceded,
            wickets,
            maiden_overs,
            wides,
            no_balls,
            byes,
            leg_byes
        ))

        conn.commit()
        return True

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

