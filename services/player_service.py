from database.db_connection import get_connection

def ensure_player_active_column():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("PRAGMA table_info(players)")

        columns = {
            row[1] for row in cursor.fetchall()
        }

        if "is_active" not in columns:
            cursor.execute("""
                ALTER TABLE players
                ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1
            """)

            connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def player_exists(player_name, dateofbirth):
    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT 1
            FROM players
            WHERE LOWER(TRIM(player_name)) = LOWER(TRIM(?))
            AND DATE(dateofbirth) = DATE(?)
            LIMIT 1
        """, (
            player_name.strip(),
            dateofbirth.isoformat()
        ))

        return cursor.fetchone() is not None

    finally:
        conn.close()


def add_player(
    player_name,
    dateofbirth=None,
    gender=None,
    batting_style=None,
    bowling_style=None,
    bowling_arm=None,
    notes=None
):
    """Insert a new player into the existing SQLite players table."""

    if not player_name or not player_name.strip():
        raise ValueError("Player name is required.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        query = """
            INSERT INTO players (
                player_name,
                dateofbirth,
                gender,
                batting_style,
                bowling_style,
                bowling_arm,
                notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """

        values = (
            player_name.strip(),
            dateofbirth,
            gender,
            batting_style,
            bowling_style,
            bowling_arm,
            notes
        )

        cursor.execute(query, values)
        connection.commit()
        return cursor.lastrowid

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_all_players():
    """Retrieve all players from the database."""

    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT *
            FROM players
            WHERE COALESCE(is_active, 1) = 1
            ORDER BY player_id DESC
        """)

        players = cursor.fetchall()

        print("Records fetched:", len(players))

        return [dict(player) for player in players]

    finally:
        connection.close()


def get_player_by_id(player_id):
    """Retrieve one player using player ID."""

    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT *
            FROM players
            WHERE player_id = ?
              AND COALESCE(is_active, 1) = 1
        """, (player_id,))

        player = cursor.fetchone()
        return dict(player) if player else None

    finally:
        connection.close()


def update_player(
    player_id,
    player_name,
    dateofbirth=None,
    gender=None,
    batting_style=None,
    bowling_style=None,
    bowling_arm=None,
    notes=None
):
    """Update an existing player."""

    if not player_name or not player_name.strip():
        raise ValueError("Player name is required.")

    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            UPDATE players
            SET
                player_name = ?,
                dateofbirth = ?,
                gender = ?,
                batting_style = ?,
                bowling_style = ?,
                bowling_arm = ?,
                notes = ?
            WHERE player_id = ?
              AND COALESCE(is_active, 1) = 1
        """, (
            player_name.strip(),
            dateofbirth,
            gender,
            batting_style,
            bowling_style,
            bowling_arm,
            notes,
            player_id
        ))

        if cursor.rowcount == 0:
            raise ValueError(f"No player found with ID {player_id}.")

        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def delete_player(player_id):
    """
    Soft-delete a player by marking is_active = 0.
    The row remains in the database for historical performance records.
    """

    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            UPDATE players
            SET is_active = 0
            WHERE player_id = ?
              AND COALESCE(is_active, 1) = 1
        """, (player_id,))

        if cursor.rowcount == 0:
            raise ValueError(
                f"No active player found with ID {player_id}."
            )

        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def search_player(player_name):
    """Search players by name."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM players
            WHERE player_name LIKE ?
              AND COALESCE(is_active, 1) = 1
            ORDER BY player_name
        """, (f"%{player_name}%",))
        
        return [dict(player) for player in cursor.fetchall()]

    finally:
        connection.close()
