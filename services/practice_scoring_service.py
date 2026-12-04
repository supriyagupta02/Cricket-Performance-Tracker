from database.db_connection import get_connection


def _rows_to_dicts(cursor):
    rows = cursor.fetchall()

    if not rows:
        return []

    # Handle dictionary-based cursor (RealDictCursor)
    if isinstance(rows[0], dict):
        return [dict(row) for row in rows]

    # Handle standard tuple-based cursor
    columns = [col[0] for col in cursor.description]

    return [
        dict(zip(columns, row))
        for row in rows
    ]


def _row_to_dict(cursor):
    """Fetch one row as a dictionary for either RealDictCursor or tuple cursors."""
    row = cursor.fetchone()
    if row is None:
        return None
    if isinstance(row, dict):
        return dict(row)
    columns = [col[0] for col in cursor.description]
    return dict(zip(columns, row))


def _row_value(row, column_name, index=0):
    """Read a value from either a dictionary row or a tuple row."""
    if row is None:
        return None
    if isinstance(row, dict):
        return row[column_name]
    return row[index]


def _table_columns(conn, table_name):
    """Return column names for a table in the public PostgreSQL schema."""
    cur = conn.cursor()
    cur.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = %s
        """,
        (table_name,),
    )
    rows = cur.fetchall()

    columns = set()

    for row in rows:
        if isinstance(row, dict):
            columns.add(row["column_name"])
        else:
            columns.add(row[0])

    return columns


def get_practice_sessions():
    """Return existing practice sessions from Supabase PostgreSQL."""

    conn = get_connection()

    try:
        cols = _table_columns(conn, "practice_sessions")

        name_expr = (
            "session_name" if "session_name" in cols
            else "practice_type" if "practice_type" in cols
            else "CAST(session_id AS TEXT)"
        )

        date_expr = (
            "session_date"
            if "session_date" in cols
            else "NULL::date"
        )

        cur = conn.cursor()

        active_filter = "WHERE isactive IS TRUE" if "isactive" in cols else ""

        cur.execute(
            f"""
            SELECT
                session_id,
                COALESCE(({name_expr})::text, '') AS session_label,
                {date_expr} AS session_date
            FROM public.practice_sessions
            {active_filter}
            ORDER BY session_date DESC NULLS LAST,
                     session_id DESC
            """
        )

        return _rows_to_dicts(cur)

    finally:
        conn.close()


def get_players():
    """Return active players; tolerate older player tables without isactive."""
    conn = get_connection()
    try:
        cols = _table_columns(conn, "players")
        where = "WHERE COALESCE(isactive, TRUE) IS TRUE" if "isactive" in cols else ""
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT player_id, player_name
            FROM public.players
            {where}
            ORDER BY player_name
            """
        )
        return _rows_to_dicts(cur)
    finally:
        conn.close()


def get_bowlers():
    """Return active players with a bowling style, if that field exists."""
    conn = get_connection()
    try:
        cols = _table_columns(conn, "players")
        filters = []
        if "isactive" in cols:
            filters.append("COALESCE(isactive, TRUE) IS TRUE")
        if "is_bowler_active" in cols:
            filters.append("COALESCE(is_bowler_active, TRUE) IS TRUE")
        if "bowling_style" in cols:
            filters.append("TRIM(COALESCE(bowling_style, '')) <> ''")
        where = ("WHERE " + " AND ".join(filters)) if filters else ""
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT player_id, player_name
            FROM public.players
            {where}
            ORDER BY player_name
            """
        )
        return _rows_to_dicts(cur)
    finally:
        conn.close()


def get_activity_by_session(session_id):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT activity_id, session_id, batter_id, bowler_id
            FROM public.practice_scoring_activities
            WHERE session_id = %s AND isactive IS TRUE
            """,
            (session_id,),
        )
        return _row_to_dict(cur)
    finally:
        conn.close()



def create_activity(session_id, batter_id, bowler_id):
    """Create one batter/bowler scoring activity for the selected practice session."""

    conn = get_connection()

    try:
        cur = conn.cursor()

        cur.execute(
            """
            INSERT INTO public.practice_scoring_activities
                (session_id, batter_id, bowler_id)
            VALUES (%s, %s, %s)
            RETURNING activity_id
            """,
            (session_id, batter_id, bowler_id),
        )

        row = cur.fetchone()

        if not row:
            raise Exception("Failed to retrieve activity_id")

        activity_id = _row_value(row, "activity_id")

        conn.commit()

        return activity_id

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()



def update_activity_players(activity_id, batter_id, bowler_id):
    """Allow changing players only before any delivery has been recorded."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COUNT(*)
            FROM public.practice_deliveries
            WHERE activity_id = %s AND isactive IS TRUE
            """,
            (activity_id,),
        )
        count_row = cur.fetchone()
        delivery_count = int(_row_value(count_row, "count") or 0)
        if delivery_count > 0:
            conn.commit()
            return False

        cur.execute(
            """
            UPDATE public.practice_scoring_activities
            SET batter_id = %s, bowler_id = %s
            WHERE activity_id = %s AND isactive IS TRUE
            """,
            (batter_id, bowler_id, activity_id),
        )
        conn.commit()
        return cur.rowcount > 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _normalise_delivery(data):
    d = dict(data)
    d["batter_runs"] = int(d.get("batter_runs") or 0)
    d["extra_runs"] = int(d.get("extra_runs") or 0)
    d["extra_type"] = (d.get("extra_type") or "NONE").strip().upper()

    allowed_extra_types = {"NONE", "WIDE", "NO_BALL", "BYE", "LEG_BYE"}
    if d["extra_type"] not in allowed_extra_types:
        raise ValueError(f"Unsupported extra type: {d['extra_type']}")

    if d["batter_runs"] < 0 or d["extra_runs"] < 0:
        raise ValueError("Batter runs and extra runs cannot be negative.")

    if d["extra_type"] in ("WIDE", "NO_BALL") and d["extra_runs"] < 1:
        raise ValueError("Wide and No Ball must include at least 1 extra run.")
    if d["extra_type"] in ("BYE", "LEG_BYE") and d["batter_runs"] != 0:
        raise ValueError("For Bye/Leg Bye, batter runs must be 0.")
    if d["extra_type"] == "WIDE" and d["batter_runs"] != 0:
        raise ValueError(
            "For a Wide, set Batter Runs to 0 and enter the complete wide total "
            "(including the 1-run penalty) in Extra Runs."
        )
    if d["extra_type"] == "NONE":
        d["extra_runs"] = 0
    if d["extra_type"] in ("BYE", "LEG_BYE"):
        d["extra_runs"] = max(0, d["extra_runs"])

    # These two columns are INTEGER in the current Supabase schema.
    d["is_wicket"] = 1 if d.get("is_wicket") else 0
    d["wicket_type"] = d.get("wicket_type") if d["is_wicket"] else None
    d["is_legal_ball"] = 0 if d["extra_type"] in ("WIDE", "NO_BALL") else 1
    return d


DELIVERY_COLUMNS = [
    "batter_runs", "extra_type", "extra_runs", "is_wicket", "wicket_type",
    "is_legal_ball", "shot_type", "footwork", "timing", "contact_quality",
    "delivery_type", "line", "length", "variation", "bowling_accuracy",
    "speed", "comments",
]


def add_delivery(activity_id, data):
    d = _normalise_delivery(data)
    values = [d.get(col) for col in DELIVERY_COLUMNS]
    columns_sql = ", ".join(DELIVERY_COLUMNS)
    placeholders = ", ".join(["%s"] * len(DELIVERY_COLUMNS))
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            f"""
            INSERT INTO public.practice_deliveries
                (activity_id, {columns_sql})
            VALUES (%s, {placeholders})
            RETURNING delivery_id
            """,
            [activity_id] + values,
        )
        row = cur.fetchone()
        if not row:
            raise RuntimeError("Delivery was inserted but no delivery_id was returned.")
        delivery_id = _row_value(row, "delivery_id")
        conn.commit()
        return delivery_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_delivery(delivery_id, data):
    d = _normalise_delivery(data)
    assignments = ", ".join(f"{col} = %s" for col in DELIVERY_COLUMNS)
    values = [d.get(col) for col in DELIVERY_COLUMNS]
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            f"""
            UPDATE public.practice_deliveries
            SET {assignments}, updated_at = CURRENT_TIMESTAMP
            WHERE delivery_id = %s AND isactive IS TRUE
            """,
            values + [delivery_id],
        )
        conn.commit()
        return cur.rowcount > 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def delete_delivery(delivery_id):
    """Soft-delete a delivery; scorecard queries automatically exclude it."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE public.practice_deliveries
            SET isactive = FALSE, updated_at = CURRENT_TIMESTAMP
            WHERE delivery_id = %s AND isactive IS TRUE
            """,
            (delivery_id,),
        )
        conn.commit()
        return cur.rowcount > 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_deliveries(activity_id):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT delivery_id, batter_runs, extra_type, extra_runs,
                   is_wicket, wicket_type, is_legal_ball,
                   shot_type, footwork, timing, contact_quality,
                   delivery_type, line, length, variation,
                   bowling_accuracy, speed, comments, created_at
            FROM public.practice_deliveries
            WHERE activity_id = %s AND isactive IS TRUE
            ORDER BY delivery_id
            """,
            (activity_id,),
        )
        return _rows_to_dicts(cur)
    finally:
        conn.close()


BOWLER_WICKET_TYPES = {
    "BOWLED", "CAUGHT", "CAUGHT_AND_BOWLED", "LBW", "STUMPED", "HIT_WICKET"
}


def get_scorecard(activity_id):
    """Calculate all figures from delivery records; no stored score totals."""
    deliveries = get_deliveries(activity_id)
    total_runs = batter_runs_total = extras_total = 0
    legal_balls = balls_faced = wickets = bowler_wickets = 0
    bowler_runs = wides = no_balls = byes = leg_byes = 0
    fours = sixes = 0

    for d in deliveries:
        br = int(d["batter_runs"] or 0)
        er = int(d["extra_runs"] or 0)
        et = d["extra_type"]
        total_runs += br + er
        batter_runs_total += br
        extras_total += er

        if et != "WIDE":
            balls_faced += 1
        if bool(d["is_legal_ball"]):
            legal_balls += 1

        if et in ("WIDE", "NO_BALL"):
            bowler_runs += br + er
        else:
            bowler_runs += br

        if et == "WIDE":
            wides += er
        elif et == "NO_BALL":
            no_balls += er
        elif et == "BYE":
            byes += er
        elif et == "LEG_BYE":
            leg_byes += er

        if br == 4:
            fours += 1
        elif br == 6:
            sixes += 1

        if bool(d["is_wicket"]):
            wickets += 1
            if d["wicket_type"] in BOWLER_WICKET_TYPES:
                bowler_wickets += 1

    overs = f"{legal_balls // 6}.{legal_balls % 6}"
    strike_rate = round((batter_runs_total / balls_faced) * 100, 2) if balls_faced else 0.0
    economy = round((bowler_runs / legal_balls) * 6, 2) if legal_balls else 0.0

    return {
        "total_runs": total_runs,
        "batter_runs": batter_runs_total,
        "extras": extras_total,
        "wickets": wickets,
        "legal_balls": legal_balls,
        "balls_faced": balls_faced,
        "overs": overs,
        "strike_rate": strike_rate,
        "bowler_runs": bowler_runs,
        "bowler_wickets": bowler_wickets,
        "economy": economy,
        "fours": fours,
        "sixes": sixes,
        "wides": wides,
        "no_balls": no_balls,
        "byes": byes,
        "leg_byes": leg_byes,
        "delivery_count": len(deliveries),
    }


def get_activity_summary(activity_id):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT a.activity_id, a.session_id,
                   a.batter_id, b.player_name AS batter_name,
                   a.bowler_id, w.player_name AS bowler_name
            FROM public.practice_scoring_activities a
            JOIN public.players b ON b.player_id = a.batter_id
            JOIN public.players w ON w.player_id = a.bowler_id
            WHERE a.activity_id = %s AND a.isactive IS TRUE
            """,
            (activity_id,),
        )
        return _row_to_dict(cur)
    finally:
        conn.close()
