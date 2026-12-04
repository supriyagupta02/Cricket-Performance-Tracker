from database.db_connection import get_connection


def _get_or_create_ground(cursor, ground_name, ground_location):
    """
    Find an existing ground (case-insensitive) or create it.
    PostgreSQL returns the generated ground_id through RETURNING.
    """
    if not ground_name or not ground_name.strip():
        raise ValueError("Ground name is required.")

    ground_name = ground_name.strip()
    ground_location = (ground_location or "").strip()

    cursor.execute(
        """
        SELECT ground_id
        FROM public.grounds
        WHERE LOWER(ground_name) = LOWER(%s)
          AND LOWER(COALESCE(ground_location, '')) = LOWER(%s)
        ORDER BY ground_id
        LIMIT 1
        """,
        (ground_name, ground_location),
    )
    ground = cursor.fetchone()

    if ground:
        return ground["ground_id"]

    cursor.execute(
        """
        INSERT INTO public.grounds (ground_name, ground_location)
        VALUES (%s, %s)
        RETURNING ground_id
        """,
        (ground_name, ground_location),
    )
    return cursor.fetchone()["ground_id"]


def add_practice_session(
    player_id,
    session_name,
    ground_name,
    ground_location,
    session_date,
    start_time,
    end_time,
    practice_type,
    notes=None,
):
    """Create a practice session in Supabase PostgreSQL."""
    if not session_name or not session_name.strip():
        raise ValueError("Session name is required.")

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            ground_id = _get_or_create_ground(
                cursor, ground_name, ground_location
            )

            cursor.execute(
                """
                INSERT INTO public.practice_sessions (
                    player_id,
                    session_name,
                    ground_id,
                    session_date,
                    start_time,
                    end_time,
                    practice_type,
                    notes
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING session_id
                """,
                (
                    player_id,
                    session_name.strip(),
                    ground_id,
                    session_date,
                    start_time,
                    end_time,
                    practice_type,
                    notes,
                ),
            )
            session = cursor.fetchone()

        conn.commit()
        return session["session_id"]

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_all_practice_sessions():
    """Return all active practice sessions, newest first."""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    ps.session_id,
                    ps.session_name,
                    ps.player_id,
                    ps.session_date,
                    ps.start_time,
                    ps.end_time,
                    ps.practice_type,
                    ps.notes,
                    g.ground_name,
                    g.ground_location
                FROM public.practice_sessions AS ps
                LEFT JOIN public.grounds AS g
                    ON ps.ground_id = g.ground_id
                WHERE COALESCE(ps.isactive, TRUE) = TRUE
                ORDER BY ps.session_date DESC NULLS LAST,
                         ps.start_time DESC NULLS LAST,
                         ps.session_id DESC
                """
            )
            return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_practice_session_by_id(session_id):
    """Return one active practice session, or None if not found."""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    ps.*,
                    g.ground_name,
                    g.ground_location
                FROM public.practice_sessions AS ps
                LEFT JOIN public.grounds AS g
                    ON ps.ground_id = g.ground_id
                WHERE ps.session_id = %s
                  AND COALESCE(ps.isactive, TRUE) = TRUE
                """,
                (session_id,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None
    finally:
        conn.close()


def update_practice_session(
    session_id,
    session_name,
    player_id,
    ground_name,
    ground_location,
    session_date,
    start_time,
    end_time,
    practice_type,
    notes=None,
):
    """Update an active practice session in Supabase PostgreSQL."""
    if not session_name or not session_name.strip():
        raise ValueError("Session name is required.")

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            ground_id = _get_or_create_ground(
                cursor, ground_name, ground_location
            )

            cursor.execute(
                """
                UPDATE public.practice_sessions
                SET
                    player_id = %s,
                    session_name = %s,
                    ground_id = %s,
                    session_date = %s,
                    start_time = %s,
                    end_time = %s,
                    practice_type = %s,
                    notes = %s
                WHERE session_id = %s
                  AND COALESCE(isactive, TRUE) = TRUE
                """,
                (
                    player_id,
                    session_name.strip(),
                    ground_id,
                    session_date,
                    start_time,
                    end_time,
                    practice_type,
                    notes,
                    session_id,
                ),
            )
            updated = cursor.rowcount > 0

        conn.commit()
        return updated

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def delete_practice_session(session_id):
    """
    Soft-delete a practice session.
    The record remains in the database for historical references.
    """
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                UPDATE public.practice_sessions
                SET isactive = FALSE
                WHERE session_id = %s
                  AND COALESCE(isactive, TRUE) = TRUE
                """,
                (session_id,),
            )
            deleted = cursor.rowcount > 0

        conn.commit()
        return deleted

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
