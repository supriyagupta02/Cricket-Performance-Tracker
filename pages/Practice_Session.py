import streamlit as st
import pandas as pd
from datetime import date, time, datetime

from services.player_service import get_all_players
from utils.pagination import paginate_dataframe, pagination_controls

from services.practice_session_service import (
    add_practice_session,
    get_all_practice_sessions,
    get_practice_session_by_id,
    update_practice_session,
    delete_practice_session,
)


# ---------------------------------------------------------
# Page setup
# ---------------------------------------------------------
st.set_page_config(
    page_title="Practice Session Management",
    page_icon="🏏",
    layout="wide",
)

st.title("🏏 Practice Session Management")


# ---------------------------------------------------------
# Session state and helpers
# ---------------------------------------------------------
if "sessions_table_version" not in st.session_state:
    st.session_state.sessions_table_version = 0

if "session_flash_message" not in st.session_state:
    st.session_state.session_flash_message = None


def refresh_session_table(message=None):
    st.session_state.sessions_table_version += 1
    if message:
        st.session_state.session_flash_message = message


def show_flash_message():
    message = st.session_state.get("session_flash_message")
    if message:
        st.success(message)
        st.session_state.session_flash_message = None


def get_player_name(player):
    keys = player.keys()
    for key in ["player_name", "name", "full_name"]:
        if key in keys:
            return player[key]
    return f"Player {player['player_id']}"


def as_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def as_time(value, default):
    if not value:
        return default
    if isinstance(value, time):
        return value
    return time.fromisoformat(str(value)[:5])


show_flash_message()


# ---------------------------------------------------------
# Load players for the player dropdown
# ---------------------------------------------------------
players = get_all_players()

player_options = {
    f"{get_player_name(player)} (ID: {player['player_id']})": player["player_id"]
    for player in players
}
player_labels = list(player_options.keys())


# ---------------------------------------------------------
# Add Practice Session dialog
# ---------------------------------------------------------
@st.dialog("Add New Practice Session", width="large")
def add_session_dialog():
    if not player_labels:
        st.warning("Please add a player before creating a practice session.")
        if st.button("Close", use_container_width=True):
            st.rerun()
        return

    practice_types = [
        "Batting",
        "Bowling",
        "Fielding",
        "Fitness",
        "Match Practice",
        "All Round Practice",
    ]

    with st.form("add_practice_session_form", clear_on_submit=False):
        st.caption("Enter the practice session details.")
        col1, col2 = st.columns(2)

        with col1:
            session_name = st.text_input(
                "Practice Session Name *",
                placeholder="Example: Morning_Batting_2026-11-30",
            )
            start_time = st.time_input("Start Time", value=time(7, 0))
            ground_name = st.text_input("Ground Name *")
            session_date = st.date_input("Practice Date", value=date.today())
            

        with col2:
            
            player_label = st.selectbox("Select Player *", player_labels)
            end_time = st.time_input("End Time", value=time(9, 0))           
            ground_location = st.text_input("Ground Location *")
            practice_type = st.selectbox("Practice Type", practice_types)

        notes = st.text_area(
            "Additional Notes",
            placeholder="Enter player details or observations...",
            height=90,
        )

        save_col, cancel_col = st.columns(2)
        with save_col:
            submitted = st.form_submit_button(
                "Save Session", type="primary", use_container_width=True
            )
        with cancel_col:
            cancelled = st.form_submit_button("Cancel", use_container_width=True)

    if cancelled:
        st.rerun()

    if submitted:
        if not session_name.strip():
            st.error("Please enter a practice session name.")
            return
        if not ground_name.strip():
            st.error("Please enter ground name.")
            return
        if not ground_location.strip():
            st.error("Please enter ground location.")
            return
        if end_time <= start_time:
            st.error("End time must be later than start time.")
            return

        try:
            add_practice_session(
                player_id=player_options[player_label],
                session_name=session_name.strip(),
                ground_name=ground_name.strip(),
                ground_location=ground_location.strip(),
                session_date=session_date.isoformat(),
                start_time=start_time.strftime("%H:%M"),
                end_time=end_time.strftime("%H:%M"),
                practice_type=practice_type,
                notes=notes,
            )
            refresh_session_table(
                f"Practice session '{session_name.strip()}' was created successfully."
            )
            st.rerun()
        except Exception as exc:
            st.error(f"Unable to create practice session: {exc}")


# ---------------------------------------------------------
# Edit Practice Session dialog
# ---------------------------------------------------------
@st.dialog("Edit Practice Session", width="large")
def edit_session_dialog(session_id):
    existing = get_practice_session_by_id(session_id)

    if existing is None:
        st.error("Selected practice session could not be found.")
        if st.button("Close", use_container_width=True):
            st.rerun()
        return

    if not player_labels:
        st.warning("No players are available. Add a player before editing a session.")
        return

    practice_types = [
        "Batting",
        "Bowling",
        "Fielding",
        "Fitness",
        "Match Practice",
        "All Round Practice",
    ]

    default_player_id = existing["player_id"]
    default_player_label = next(
        (label for label, pid in player_options.items() if pid == default_player_id),
        player_labels[0],
    )

    default_type = existing["practice_type"] or "Batting"
    if default_type not in practice_types:
        practice_types.append(default_type)

    with st.form(f"edit_practice_session_form_{session_id}"):
        st.caption("Update the practice session details.")
        col1, col2 = st.columns(2)

        with col1:
            session_name = st.text_input(
                "Practice Session Name *",
                value=existing["session_name"] or "",
            )
            player_label = st.selectbox(
                "Select Player *",
                player_labels,
                index=player_labels.index(default_player_label),
            )
            session_date = st.date_input(
                "Practice Date", value=as_date(existing["session_date"])
            )
            start_time = st.time_input(
                "Start Time", value=as_time(existing["start_time"], time(7, 0))
            )

        with col2:
            end_time = st.time_input(
                "End Time", value=as_time(existing["end_time"], time(9, 0))
            )
            ground_name = st.text_input(
                "Ground Name *", value=existing["ground_name"] or ""
            )
            ground_location = st.text_input(
                "Ground Location *", value=existing["ground_location"] or ""
            )
            practice_type = st.selectbox(
                "Practice Type",
                practice_types,
                index=practice_types.index(default_type),
            )

        notes = st.text_area(
            "Additional Notes",
            value=existing["notes"] or "",
            height=90,
        )

        save_col, cancel_col = st.columns(2)
        with save_col:
            submitted = st.form_submit_button(
                "Update Session", type="primary", use_container_width=True
            )
        with cancel_col:
            cancelled = st.form_submit_button("Cancel", use_container_width=True)

    if cancelled:
        st.rerun()

    if submitted:
        if not session_name.strip():
            st.error("Please enter a practice session name.")
            return
        if not ground_name.strip():
            st.error("Please enter ground name.")
            return
        if not ground_location.strip():
            st.error("Please enter ground location.")
            return
        if end_time <= start_time:
            st.error("End time must be later than start time.")
            return

        try:
            # Parameter order follows update_practice_session() in the service:
            # session_id, session_name, player_id, ground_name, ...
            update_practice_session(
                session_id=session_id,
                session_name=session_name.strip(),
                player_id=player_options[player_label],
                ground_name=ground_name.strip(),
                ground_location=ground_location.strip(),
                session_date=session_date.isoformat(),
                start_time=start_time.strftime("%H:%M"),
                end_time=end_time.strftime("%H:%M"),
                practice_type=practice_type,
                notes=notes,
            )
            refresh_session_table(
                f"Practice session '{session_name.strip()}' was updated successfully."
            )
            st.rerun()
        except Exception as exc:
            st.error(f"Unable to update practice session: {exc}")


# ---------------------------------------------------------
# Delete confirmation dialog
# ---------------------------------------------------------
@st.dialog("Confirm Delete", width="small")
def delete_session_dialog(session_id):
    session = get_practice_session_by_id(session_id)

    if session is None:
        st.warning("This practice session could not be found.")
        if st.button("Close", use_container_width=True):
            st.rerun()
        return

    st.warning(
        f"Are you sure you want to delete '{session['session_name']}'?"
    )
    st.caption("The session will be deactivated and hidden from the active sessions list.")

    confirm_col, cancel_col = st.columns(2)
    with confirm_col:
        confirm = st.button(
            "Yes, Delete", type="primary", use_container_width=True,
            key=f"confirm_delete_session_{session_id}",
        )
    with cancel_col:
        cancel = st.button(
            "Cancel", use_container_width=True,
            key=f"cancel_delete_session_{session_id}",
        )

    if cancel:
        st.rerun()

    if confirm:
        try:
            deleted = delete_practice_session(session_id)
            if deleted:
                refresh_session_table(
                    f"Practice session '{session['session_name']}' was moved to inactive records successfully."
                )
            else:
                st.warning("The practice session was not deactivated. It may already be inactive or no longer exist.")
                return
            st.rerun()
        except Exception as exc:
            st.error(f"Unable to deactivate practice session: {exc}")


# ---------------------------------------------------------
# Page heading and Add button
# ---------------------------------------------------------
heading_col, add_col = st.columns([5, 1])
with heading_col:
    st.subheader("Registered Practice Sessions")
with add_col:
    if st.button(
        "＋ Add Session",
        type="primary",
        use_container_width=True,
        key="open_add_session_dialog",
    ):
        add_session_dialog()


# ---------------------------------------------------------
# Search and practice type filter
# ---------------------------------------------------------
sessions = get_all_practice_sessions()

if sessions:
    sessions_df = pd.DataFrame([dict(session) for session in sessions])

    # Add player name for display and searchable filtering.
    player_name_by_id = {
        player["player_id"]: get_player_name(player)
        for player in players
    }
    sessions_df["player_name"] = sessions_df["player_id"].map(
        player_name_by_id
    ).fillna("Unknown Player")

    search_col, filter_col = st.columns([5, 1])
    with search_col:
        search_text = st.text_input(
            "Search practice sessions",
            placeholder="⌕  Search session, player, ground or location...",
            label_visibility="collapsed",
            key="practice_session_search",
        )

    practice_type_values = sorted(
        str(value)
        for value in sessions_df["practice_type"].dropna().unique()
        if str(value).strip()
    )
    with filter_col:
        practice_type_filter = st.selectbox(
            "Practice type filter",
            options=["All Practice Types"] + practice_type_values,
            label_visibility="collapsed",
            key="practice_session_type_filter",
        )

    # Reset pagination when search/filter values change.
    filter_signature = (
        search_text.strip().lower(),
        practice_type_filter,
    )
    if st.session_state.get("practice_sessions_filter_signature") != filter_signature:
        st.session_state["practice_sessions_filter_signature"] = filter_signature
        st.session_state["practice_sessions_page"] = 1

    # Search across session name, player, ground and location.
    filtered_sessions_df = sessions_df.copy()
    if search_text.strip():
        searchable_columns = [
            "session_name",
            "player_name",
            "ground_name",
            "ground_location",
        ]
        search_mask = pd.Series(False, index=filtered_sessions_df.index)
        for column in searchable_columns:
            search_mask |= (
                filtered_sessions_df[column]
                .fillna("")
                .astype(str)
                .str.contains(search_text.strip(), case=False, na=False)
            )
        filtered_sessions_df = filtered_sessions_df[search_mask]

    if practice_type_filter != "All Practice Types":
        filtered_sessions_df = filtered_sessions_df[
            filtered_sessions_df["practice_type"] == practice_type_filter
        ]

    st.caption(
        f"Showing {len(filtered_sessions_df)} matching practice session(s). "
        "Select one session to edit or delete."
    )

    # Prepare columns for the UI. Keep Session ID internally but hide it.
    display_columns = [
        "session_id",
        "session_name",
        "player_name",
        "session_date",
        "start_time",
        "end_time",
        "ground_name",
        "ground_location",
        "practice_type",
    ]
    filtered_sessions_df = filtered_sessions_df.reindex(columns=display_columns)
    filtered_sessions_df = filtered_sessions_df.rename(
        columns={
            "session_id": "Session ID",
            "session_name": "Practice Session Name",
            "player_name": "Player",
            "session_date": "Practice Date",
            "start_time": "Start Time",
            "end_time": "End Time",
            "ground_name": "Ground Name",
            "ground_location": "Ground Location",
            "practice_type": "Practice Type",
        }
    )
    filtered_sessions_df["End Time"] = filtered_sessions_df["End Time"].fillna("Not specified")

    if not filtered_sessions_df.empty:
        page_sessions_df = paginate_dataframe(
            df=filtered_sessions_df,
            key="practice_sessions",
            page_size=10,
        ).copy()
        page_sessions_df.insert(0, "Select", False)

        editor_key = (
            f"practice_session_editor_{st.session_state.sessions_table_version}_"
            f"{st.session_state.get('practice_sessions_page', 1)}_"
            f"{search_text.strip().lower()}_{practice_type_filter}"
        )
        edited_df = st.data_editor(
            page_sessions_df,
            key=editor_key,
            use_container_width=True,
            hide_index=True,
            num_rows="fixed",
            disabled=[
                "Session ID",
                "Practice Session Name",
                "Player",
                "Practice Date",
                "Start Time",
                "End Time",
                "Ground Name",
                "Ground Location",
                "Practice Type",
            ],
            column_config={
                "Session ID": None,
                "Select": st.column_config.CheckboxColumn(
                    "Select",
                    help="Select one practice session to edit or delete.",
                    default=False,
                    width="small",
                ),
            },
        )

        # Keep pagination controls below the table, matching Player UI.
        pagination_controls(
            df=filtered_sessions_df,
            key="practice_sessions",
            page_size=10,
        )

        selected_rows = edited_df[edited_df["Select"]]
        selected_ids = selected_rows["Session ID"].tolist()

        spacer, edit_col, delete_col = st.columns([6, 1, 1])
        with edit_col:
            edit_clicked = st.button(
                "✏️ Edit",
                use_container_width=True,
                disabled=len(selected_ids) != 1,
                key="edit_selected_session",
            )
        with delete_col:
            delete_clicked = st.button(
                "🗑️ Delete",
                use_container_width=True,
                disabled=len(selected_ids) != 1,
                key="delete_selected_session",
            )

        if len(selected_ids) > 1:
            st.warning("Please select only one practice session at a time.")

        if edit_clicked and len(selected_ids) == 1:
            edit_session_dialog(int(selected_ids[0]))

        if delete_clicked and len(selected_ids) == 1:
            delete_session_dialog(int(selected_ids[0]))
    else:
        st.info("No practice sessions match your search/filter. Try changing the search text or practice type.")
else:
    st.info("No practice sessions available yet. Use Add Session to create one.")

if not players:
    st.info("Add a player before creating a practice session.")
