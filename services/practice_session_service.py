
from database.db_connection import get_connection


def add_practice_session(
    player_id,
    session_name,
    ground_name,
    ground_location,
    session_date,
    start_time,
    end_time,
    practice_type,
    notes
):
    conn = get_connection()

    try:
        cursor = conn.cursor()

        # Check whether ground already exists
        cursor.execute("""
            SELECT ground_id
            FROM grounds
            WHERE LOWER(ground_name) = LOWER(?)
            AND LOWER(ground_location) = LOWER(?)
        """, (ground_name, ground_location))

        ground = cursor.fetchone()

        if ground:
            ground_id = ground["ground_id"]
        else:
            cursor.execute("""
                INSERT INTO grounds
                (ground_name, ground_location)
                VALUES (?, ?)
            """, (ground_name, ground_location))

            ground_id = cursor.lastrowid

        # Insert practice session
        cursor.execute("""
            INSERT INTO practice_sessions
            (
                player_id,
                session_name,
                ground_id,
                session_date,
                start_time,
                end_time,
                practice_type,
                notes
            )
            VALUES (?,?, ?, ?, ?, ?, ?, ?)
        """, (
            player_id,
            session_name.strip(),
            ground_id,
            session_date,
            start_time,
            end_time,
            practice_type,
            notes
        ))

        conn.commit()
        return cursor.lastrowid

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_all_practice_sessions():
    conn = get_connection()

    try:
        return conn.execute("""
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
            FROM practice_sessions ps
            JOIN grounds g
                ON ps.ground_id = g.ground_id
             WHERE COALESCE(ps.is_active, 1) = 1
            ORDER BY ps.session_date DESC,
                     ps.start_time DESC
        """).fetchall()

    finally:
        conn.close()


def get_practice_session_by_id(session_id):
    conn = get_connection()

    try:
        return conn.execute("""
            SELECT
                ps.*,
                g.ground_name,
                g.ground_location
            FROM practice_sessions ps
            JOIN grounds g
                ON ps.ground_id = g.ground_id
            WHERE ps.session_id = ?
                 AND COALESCE(ps.is_active, 1) = 1
        """, (session_id,)).fetchone()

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
    notes
):
    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT ground_id
            FROM grounds
            WHERE LOWER(ground_name) = LOWER(?)
            AND LOWER(ground_location) = LOWER(?)
        """, (ground_name, ground_location))

        ground = cursor.fetchone()

        if ground:
            ground_id = ground["ground_id"]
        else:
            cursor.execute("""
                INSERT INTO grounds
                (ground_name, ground_location)
                VALUES (?, ?)
            """, (ground_name, ground_location))

            ground_id = cursor.lastrowid

        cursor.execute("""
            UPDATE practice_sessions
            SET
                player_id = ?,
                session_name = ?,
                ground_id = ?,
                session_date = ?,
                start_time = ?,
                end_time = ?,
                practice_type = ?,
                notes = ?
            WHERE session_id = ?
        """, (
            player_id,
            session_name,
            ground_id,
            session_date,
            start_time,
            end_time,
            practice_type,
            notes,
            session_id
        ))

        conn.commit()
        return cursor.rowcount > 0

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def delete_practice_session(session_id):
    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE practice_sessions
            SET is_active = 0
            WHERE session_id = ?
              AND COALESCE(is_active, 1) = 1
        """, (session_id,))

        conn.commit()
        return cursor.rowcount > 0

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()