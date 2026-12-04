
import streamlit as st

from services.bowling_service import (
    get_all_bowlers,
    get_all_Session,
    save_bowling_details
)

st.set_page_config(
    page_title="Bowler Details",
    page_icon="🏏",
    layout="wide"
)

st.title("🏏 Add Bowler Details")

st.write("Record bowling performance for a Practice Session.")

# Fetch dropdown data
bowlers = get_all_bowlers()
sessions = get_all_Session()

if not bowlers:
    st.warning("No bowlers found. Please add players first.")
    st.stop()

if not sessions:
    st.warning("No session found. Please create a session first.")
    st.stop()

# Convert records into dropdown options
bowler_options = {
    row["player_name"]: row["player_id"]
    for row in bowlers
}


session_options = {
    row["session_name"]: row["session_id"]
    for row in sessions
}

def clear_bowler_form():

     # Clear dropdown selections
    st.session_state["selected_session"] = None
    st.session_state["selected_bowler"] = None

     # Reset bowling figures
    keys_to_reset = [
        "overs",
        "balls",
        "runs",
        "wickets",
        "maidens",
        "wides",
        "no_balls",
        "byes",
        "leg_byes"
    ]

    for key in keys_to_reset:
        st.session_state[key] = 0


with st.form("bowler_details_form"):

    #st.subheader("Match Information")

    col1, col2 = st.columns(2)

    with col1:
        selected_session = st.selectbox(
            "Select Session *",
            options=list(session_options.keys()),
            index=None,
            placeholder="Select Practice Session",
            key="selected_session"
        )

    with col2:
        selected_bowler = st.selectbox(
            "Select Bowler *",
            options=list(bowler_options.keys()),
            index=None,
            placeholder="Select Bowler",
            key="selected_bowler"
        )

    #st.divider()

    #st.subheader("Bowling Figures")

    col1, col2, col3 = st.columns(3)

    with col1:
        overs = st.number_input(
            "Overs Bowled",
            min_value=0,
            max_value=50,
            value=0,
            step=1,
            key="overs"
        )

    with col2:
        balls = st.number_input(
            "Additional Balls",
            min_value=0,
            max_value=5,
            value=0,
            step=1,
            key="balls"
        )

    with col3:
        runs = st.number_input(
            "Runs Conceded",
            min_value=0,
            value=0,
            step=1,
            key="runs"
        )

    col4, col5, col6 = st.columns(3)

    with col4:
        wickets = st.number_input(
            "Wickets",
            min_value=0,
            value=0,
            step=1,
            key="wickets"
        )

    with col5:
        maidens = st.number_input(
            "Maiden Overs",
            min_value=0,
            value=0,
            step=1,
            key="maidens"
        )

    with col6:
        wides = st.number_input(
            "Wides",
            min_value=0,
            value=0,
            step=1,
            key="wides"
        )

    col7, col8, col9= st.columns(3)

    with col7:
        no_balls = st.number_input(
            "No Balls",
            min_value=0,
            value=0,
            step=1,
            key="no_balls"
        )

    with col8:
        byes = st.number_input(
            "Byes",
            min_value=0,
            value=0,
            step=1,
            key="byes"
        )
    with col9:
        leg_byes = st.number_input(
        "Leg Byes",
        min_value=0,
        value=0,
        step=1,
        key="leg_byes"
    )

    # Save and Cancel buttons - right aligned
    st.write("")
    spacer, save_col, cancel_col = st.columns([12 ,2, 1])

    with save_col:
        save_clicked = st.form_submit_button(
            "Save Details",
            use_container_width=True,
        )

    with cancel_col:
        cancel_clicked = st.form_submit_button(
        "Cancel",
        use_container_width=True,
        on_click=clear_bowler_form
    )


if save_clicked:

    session_id = session_options[selected_session]
    bowler_id = bowler_options[selected_bowler]

    try:
        save_bowling_details(
            practice_id=session_id,
            bowler_id=bowler_id,
            overs_bowled=overs,
            balls_bowled=balls,
            runs_conceded=runs,
            wickets=wickets,
            maiden_overs=maidens,
            wides=wides,
            no_balls=no_balls,
            byes=byes,
            leg_byes=leg_byes
        )

        st.success(
            f"Bowling details saved for {selected_bowler}!"
        )

    except Exception as e:
        st.error(f"Unable to save details: {e}")




    

    
