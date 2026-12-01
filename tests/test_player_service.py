
from services import player_service
from database.db_connection import get_connection




def test_player_service():

    test_player_name = "TEST_Player_Service_Check"
    player_id = None

    print("\n========== PLAYER SERVICE TEST ==========")

    try:
        # 1. Test Add Player
        print("\n1. Testing add_player()")

        player_id = player_service.add_player(
            player_name=test_player_name
        )

        assert player_id is not None, "Player was not added!"

        print("PASS: Player added successfully.")
        print("Player ID:", player_id)

        # 2. Test Get Player By ID
        print("\n2. Testing get_player_by_id()")

        player = player_service.get_player_by_id(player_id)

        assert player is not None, "Player not found!"

        print("PASS: Player retrieved successfully.")
        print("Player Details:", player)

        # 3. Test Get All Players
        print("\n3. Testing get_all_players()")

        players = player_service.get_all_players()

        assert len(players) > 0, "No players found!"

        print("PASS: Players retrieved successfully.")
        print("Total Players:", len(players))

        # 4. Test Search Player
        print("\n4. Testing search_player()")

        search_results = player_service.search_player(
            test_player_name
        )

        assert len(search_results) > 0, "Search failed!"

        print("PASS: Player search successful.")
        print("Search Results:", search_results)

    except Exception as e:
        print("\nTEST FAILED!")
        print("Error:", e)

    finally:
        # Remove only the temporary test player
        if player_id is not None:
            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute(
                "DELETE FROM players WHERE player_id = ?",
                (player_id,)
            )

            conn.commit()
            conn.close()

            print("\nTemporary test player removed.")

    print("\n========== TEST COMPLETED ==========")


if __name__ == "__main__":
    test_player_service()
