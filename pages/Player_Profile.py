import streamlit as st
import pandas as pd
from datetime import date, datetime

from services.player_service import (
    add_player,
    get_all_players,
    get_player_by_id,
    update_player,
    delete_player,
    player_exists
)
from database.db_connection import initialize_database
from utils.pagination import paginate_dataframe, pagination_controls


# ---------------------------------------------------------
# Page setup
# ---------------------------------------------------------
st.set_page_config(
    page_title="Player Management | Cricket IQ",
    page_icon="🏏",
    layout="wide",
)

initialize_database()

st.title("Player Management")


# ---------------------------------------------------------
# Session state
# ---------------------------------------------------------
if "players_table_version" not in st.session_state:
    st.session_state.players_table_version = 0

if "player_flash_message" not in st.session_state:
    st.session_state.player_flash_message = None


# ---------------------------------------------------------
# Helpers
# ---------------------------------------------------------
def to_date(value):
    if not value:
        return date(2000, 1, 1)
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return date(2000, 1, 1)


def refresh_player_table():
    st.session_state.players_table_version += 1
    st.session_state["players_page"] = 1


def show_flash_message():
    message = st.session_state.get("player_flash_message")
    if message:
        st.success(message)
        st.session_state.player_flash_message = None


show_flash_message()

# ---------------------------------------------------------
# Add Player modal
# ---------------------------------------------------------
@st.dialog("Add New Player", width="large")
def add_player_dialog():
    batting_options = ["Right Handed", "Left Handed"]
    bowling_options = [
        "Not Applicable",
        "Fast",
        "Fast Medium",
        "Medium Pace",
        "Off Spin",
        "Leg Spin",
        "Left Arm Orthodox",
        "Left Arm Chinaman",
    ]
    arm_options = ["Not Applicable", "Right Arm", "Left Arm"]
    gender_options = ["Female", "Male", "Other", "Prefer not to say"]

    with st.form("add_player_modal_form", clear_on_submit=False):
        st.caption("Enter the player's basic cricket and personal details.")

        left_col, right_col = st.columns(2)

        with left_col:
            player_name = st.text_input(
                "Player Name *",
                placeholder="Enter player name",
            )
            batting_style = st.selectbox(
                "Batting Style",
                batting_options,
            )
            bowling_style = st.selectbox(
                "Bowling Style",
                bowling_options,
            )

        with right_col:
            gender = st.selectbox("Gender", gender_options)
            dob = st.date_input(
                "Date of Birth",
                value=date(2026, 1, 1),
                min_value=date(1900, 1, 1),
                max_value=date.today(),
                format="YYYY-MM-DD",

                
            )
            bowling_arm = st.selectbox(
                "Bowling Arm",
                arm_options,
            )

        notes = st.text_area(
            "Additional Notes",
            placeholder="Enter any additional player details...",
            height=90,
        )

        save_col, cancel_col = st.columns([1, 1])
        with save_col:
            save_clicked = st.form_submit_button(
                "Save Player",
                type="primary",
                use_container_width=True,
            )
        with cancel_col:
            cancel_clicked = st.form_submit_button(
                "Cancel",
                use_container_width=True,
            )

    if cancel_clicked:
        # Rerunning the main app dismisses the dialog without saving.
        st.rerun()

    if save_clicked:
        if not player_name.strip():
            st.error("Player Name is required.")
            return
        if player_exists(player_name.strip(), dob):
            st.warning(
                f"Player already exists! "
                f"{player_name.strip()} with DOB "
                f"{dob.strftime('%d-%m-%Y')} is already registered."
            )
            return
        

        try:
            add_player(
                player_name=player_name.strip(),
                dateofbirth=dob,
                gender=gender,
                batting_style=batting_style,
                bowling_style=bowling_style,
                bowling_arm=bowling_arm,
                notes=notes,
            )
            refresh_player_table()
            st.session_state.player_flash_message = (
                f"{player_name.strip()} was added successfully."
            )
            # Successful rerun closes the dialog and refreshes the player list.
            st.rerun()
        except Exception as exc:
            st.error(f"Unable to add player: {exc}")


# ---------------------------------------------------------
# Edit Player modal
# ---------------------------------------------------------
@st.dialog("Edit Player", width="large")
def edit_player_dialog(player_id):
    selected_player = get_player_by_id(player_id)

    if not selected_player:
        st.error("Selected player could not be found.")
        if st.button("Close"):
            st.rerun()
        return

    batting_options = ["Right Handed", "Left Handed"]
    bowling_options = [
        "Not Applicable", "Fast", "Fast Medium", "Medium Pace",
        "Off Spin", "Leg Spin", "Left Arm Orthodox", "Left Arm Chinaman",
    ]
    arm_options = ["Not Applicable", "Right Arm", "Left Arm"]
    gender_options = ["Female", "Male", "Other", "Prefer not to say"]

    default_batting = selected_player.get("batting_style") or "Right Handed"
    default_bowling = selected_player.get("bowling_style") or "Not Applicable"
    default_arm = selected_player.get("bowling_arm") or "Not Applicable"
    default_gender = selected_player.get("gender") or "Female"

    with st.form(f"edit_player_modal_form_{player_id}"):
        st.caption("Update the player's cricket and personal details.")

        left_col, right_col = st.columns(2)

        with left_col:
            edit_name = st.text_input(
                "Player Name *",
                value=selected_player.get("player_name", ""),
            )
            edit_batting = st.selectbox(
                "Batting Style",
                batting_options,
                index=batting_options.index(default_batting)
                if default_batting in batting_options else 0,
            )
            edit_bowling = st.selectbox(
                "Bowling Style",
                bowling_options,
                index=bowling_options.index(default_bowling)
                if default_bowling in bowling_options else 0,
            )

        with right_col:
            edit_gender = st.selectbox(
                "Gender",
                gender_options,
                index=gender_options.index(default_gender)
                if default_gender in gender_options else 0,
            )
            edit_dob = st.date_input(
                "Date of Birth",
                value=to_date(selected_player.get("dateofbirth")),
                min_value=date(1900, 1, 1),
                max_value=date.today(),
                format="YYYY-MM-DD",
            )
            edit_arm = st.selectbox(
                "Bowling Arm",
                arm_options,
                index=arm_options.index(default_arm)
                if default_arm in arm_options else 0,
            )

        edit_notes = st.text_area(
            "Additional Notes",
            value=selected_player.get("notes") or "",
            height=90,
        )

        save_col, cancel_col = st.columns(2)
        with save_col:
            update_clicked = st.form_submit_button(
                "Update Player",
                type="primary",
                use_container_width=True,
            )
        with cancel_col:
            cancel_clicked = st.form_submit_button(
                "Cancel",
                use_container_width=True,
            )

    if cancel_clicked:
        st.rerun()

    if update_clicked:
        if not edit_name.strip():
            st.error("Player Name is required.")
            return

        try:
            update_player(
                player_id=player_id,
                player_name=edit_name.strip(),
                dateofbirth=edit_dob,
                gender=edit_gender,
                batting_style=edit_batting,
                bowling_style=edit_bowling,
                bowling_arm=edit_arm,
                notes=edit_notes,
            )
            refresh_player_table()
            st.session_state.player_flash_message = (
                f"{edit_name.strip()} was updated successfully."
            )
            st.rerun()
        except Exception as exc:
            st.error(f"Unable to update player: {exc}")


# ---------------------------------------------------------
# Delete confirmation modal
# ---------------------------------------------------------
@st.dialog("Confirm Delete", width="small")
def delete_player_dialog(player_id):
    player_to_delete = get_player_by_id(player_id)

    if not player_to_delete:
        st.warning("This player could not be found. The player list may have changed.")
        if st.button("Close"):
            st.rerun()
        return

    st.warning(
        f"Are you sure you want to delete "
        f"'{player_to_delete['player_name']}'?"
    )

    spacer, confirm_col, cancel_col = st.columns([1, 0.5, 0.4])
    with confirm_col:
        confirm_clicked = st.button(
            "Yes, Delete",
            type="primary",
            use_container_width=False,
            key=f"confirm_delete_player_{player_id}",
        )

    with cancel_col:
        cancel_clicked = st.button(
            "Cancel",
            use_container_width=False,
            key=f"cancel_delete_player_{player_id}",
        )

    if cancel_clicked:
        st.rerun()

    if confirm_clicked:
        try:
            delete_player(player_id)
            refresh_player_table()
            st.session_state.player_flash_message = (
                f"{player_to_delete['player_name']} was deleted successfully."
            )
            st.rerun()
        except Exception as exc:
            st.error(f"Unable to delete player: {exc}")


# ---------------------------------------------------------
# Load players once for this page run
# ---------------------------------------------------------
players = get_all_players()
players_df = pd.DataFrame(players)

if not players_df.empty:
    # Use a consistent set of columns; retain player_id internally for actions.
    display_columns = [
        "player_id",
        "player_name",
        "batting_style",
        "bowling_style",
        "bowling_arm",
    ]
    players_df = players_df.reindex(columns=display_columns)
else:
    players_df = pd.DataFrame(
        columns=[
            "player_id",
            "player_name",
            "batting_style",
            "bowling_style",
            "bowling_arm",
        ]
    )


# ---------------------------------------------------------
# Summary cards
# Counts are calculated from the same player query above.
# The current database schema does not have Active/Created Date fields,
# so we show measurable categories instead of invented Active/New counts.
# ---------------------------------------------------------
total_players = len(players_df)
total_batters = (
    players_df["batting_style"].fillna("").astype(str).str.strip().ne("").sum()
    if total_players else 0
)
total_bowlers = (
    players_df["bowling_style"]
    .fillna("Not Applicable")
    .astype(str)
    .str.strip()
    .ne("Not Applicable")
    .sum()
    if total_players else 0
)

#st.markdown("♙")
#st.metric("Total Registered Players :", total_players)

#    card1, card2, card3 = st.columns(3)
#    with card1:
#        with st.container(border=True):
#            st.markdown("♙")
#            st.metric("Total Players", total_players)

#    with card2:
#        with st.container(border=True):
#           st.markdown("🏏")
#            st.metric("Batters", int(total_batters))

#    with card3:
#        with st.container(border=True):
#            st.markdown("🎯")
#            st.metric("Bowlers", int(total_bowlers))

#    show_flash_message()
#    st.divider()


# ---------------------------------------------------------
# Registered Players heading and Add button
# ---------------------------------------------------------
heading_col, add_col = st.columns([5, 1])

with heading_col:
    st.subheader(f"Total Registered Players: {total_players}")

with add_col:
    if st.button(
        "＋ Add Player",
        type="primary",
        use_container_width=True,
        key="open_add_player_dialog",
    ):
        add_player_dialog()


# ---------------------------------------------------------
# Search and bowling filter
# ---------------------------------------------------------
search_col, filter_col = st.columns([5, 1])

with search_col:
    search_text = st.text_input(
        "Search player",
        placeholder="⌕  Search player...",
        label_visibility="collapsed",
        key="player_search",
    )

with filter_col:
    bowling_filter = st.selectbox(
        "Bowling filter",
        options=["All Bowling Styles"] + sorted(
            [
                str(value)
                for value in players_df.get("bowling_style", pd.Series(dtype=str))
                .dropna()
                .unique()
                if str(value).strip()
            ]
        ),
        label_visibility="collapsed",
        key="player_bowling_filter",
    )


# Reset pagination when the search or filter changes.
filter_signature = (search_text.strip().lower(), bowling_filter)
if st.session_state.get("players_filter_signature") != filter_signature:
    st.session_state["players_filter_signature"] = filter_signature
    st.session_state["players_page"] = 1

# Filter the already-loaded DataFrame; no extra database call.
filtered_players_df = players_df.copy()

if search_text.strip():
    filtered_players_df = filtered_players_df[
        filtered_players_df["player_name"]
        .fillna("")
        .astype(str)
        .str.contains(search_text.strip(), case=False, na=False)
    ]

if bowling_filter != "All Bowling Styles":
    filtered_players_df = filtered_players_df[
        filtered_players_df["bowling_style"] == bowling_filter
    ]

st.caption(
    f"Showing {len(filtered_players_df)} matching player(s). "
    "Select one player to edit or delete."
)


# ---------------------------------------------------------
# Player table and pagination
# ---------------------------------------------------------
if not filtered_players_df.empty:
    page_players_df = paginate_dataframe(
        df=filtered_players_df,
        key="players",
        page_size=10,
    ).copy()

    page_players_df.insert(0, "Select", False)

    editor_key = (
        f"players_editor_{st.session_state.players_table_version}_"
        f"{st.session_state.get('players_page', 1)}_"
        f"{search_text.strip().lower()}_{bowling_filter}"
    )

    edited_players = st.data_editor(
        page_players_df,
        key=editor_key,
        hide_index=True,
        use_container_width=True,
        num_rows="fixed",
        disabled=[
            "player_id",
            "player_name",
            "batting_style",
            "bowling_style",
            "bowling_arm",
        ],
        column_config={
            "Select": st.column_config.CheckboxColumn(
                "Select",
                help="Select one player for Edit or Delete.",
                default=False,
                width="small",
            ),
            "player_id": None,
            "player_name": st.column_config.TextColumn(
                "Player",
                width="large",
            ),
            "batting_style": st.column_config.TextColumn(
                "Batting",
                width="medium",
            ),
            "bowling_style": st.column_config.TextColumn(
                "Bowling",
                width="medium",
            ),
            "bowling_arm": None,
        },
    )

    # Pagination controls are deliberately placed AFTER the table.
    pagination_controls(
        df=filtered_players_df,
        key="players",
        page_size=10,
    )

    selected_rows = edited_players[edited_players["Select"]]
    selected_ids = selected_rows["player_id"].tolist()

    spacer, edit_col, delete_col = st.columns([6, 1, 1])

    with edit_col:
        edit_clicked = st.button(
            "✏️ Edit",
            use_container_width=True,
            disabled=len(selected_ids) != 1,
            key="edit_selected_player",
        )

    with delete_col:
        delete_clicked = st.button(
            "🗑️ Delete",
            use_container_width=True,
            disabled=len(selected_ids) != 1,
            key="delete_selected_player",
        )

    if len(selected_ids) > 1:
        st.warning("Please select only one player at a time.")

    if edit_clicked and len(selected_ids) == 1:
        edit_player_dialog(selected_ids[0])

    if delete_clicked and len(selected_ids) == 1:
        delete_player_dialog(selected_ids[0])

else:
    st.info("No players match your search/filter. Use Add Player to register a player.")

