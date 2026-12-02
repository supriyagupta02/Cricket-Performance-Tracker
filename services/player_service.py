from database.db_connection import get_connection

def player_exists(player_name, dob):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT COUNT(*) AS count
            FROM players
            WHERE LOWER(player_name) = LOWER(%s)
              AND dateofbirth = %s
              AND COALESCE(isactive, TRUE) = TRUE
        """, (player_name, dob))

        result = cursor.fetchone()
        return result["count"] > 0

    finally:
        cursor.close()
        connection.close()



def add_player(
    player_name,
    dateofbirth=None,
    gender=None,
    batting_style=None,
    bowling_style=None,
    bowling_arm=None,
    notes=None
):
    """Insert a new player into Supabase PostgreSQL players table."""

    if not player_name or not player_name.strip():
        raise ValueError("Player name is required.")

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            query = """
                INSERT INTO public.players (
                    player_name,
                    dateofbirth,
                    gender,
                    batting_style,
                    bowling_style,
                    bowling_arm,
                    notes
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING player_id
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

            result = cursor.fetchone()

            connection.commit()

            return result["player_id"]

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()




def get_all_players():
    """Retrieve all active players from Supabase PostgreSQL."""

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT *
                FROM public.players
                WHERE COALESCE(isactive, TRUE) = TRUE
                ORDER BY player_id DESC
            """)

            players = cursor.fetchall()

            print("Records fetched:", len(players))

            return [dict(player) for player in players]

    finally:
        connection.close()


def get_player_by_id(player_id):
    """Retrieve one active player using player ID from Supabase."""

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT *
                FROM public.players
                WHERE player_id = %s
                  AND COALESCE(isactive, TRUE) = TRUE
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
    """Update an existing player in Supabase PostgreSQL."""

    if not player_name or not player_name.strip():
        raise ValueError("Player name is required.")

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                UPDATE public.players
                SET
                    player_name = %s,
                    dateofbirth = %s,
                    gender = %s,
                    batting_style = %s,
                    bowling_style = %s,
                    bowling_arm = %s,
                    notes = %s
                WHERE player_id = %s
                  AND COALESCE(isactive, TRUE) = TRUE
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
                raise ValueError(
                    f"No player found with ID {player_id}."
                )

            connection.commit()
            return True

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()



def delete_player(player_id):
    """
    Soft-delete a player by marking isactive = 0.
    The row remains in the database for historical performance records.
    """

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                UPDATE public.players
                SET isactive = FALSE
                WHERE player_id = %s
                  AND COALESCE(isactive, TRUE) = TRUE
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
    """Search active players by name."""

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT *
                FROM public.players
                WHERE player_name ILIKE %s
                  AND COALESCE(isactive, TRUE) = TRUE
                ORDER BY player_name
            """, (f"%{player_name}%",))

            return [dict(player) for player in cursor.fetchall()]

    finally:
        connection.close()
