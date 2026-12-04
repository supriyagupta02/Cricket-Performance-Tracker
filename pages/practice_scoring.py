import streamlit as st
import pandas as pd

from services import practice_scoring_service as scoring

# Do not call st.set_page_config here if your main app.py already calls it.

st.title("🏏 Player Performance Tracker")

def player_name(player_id, players):
    return next(
        (p["player_name"] for p in players if p["player_id"] == player_id),
        "Unknown"
    )


def make_delivery_label(delivery, index, previous_legal_balls):
    over_ball = (
        f"{previous_legal_balls // 6 + 1}." 
        f"{previous_legal_balls % 6 + 1}"
    )
    result = f"{delivery['batter_runs']} batter run(s)"
    if delivery["extra_type"] != "NONE":
        result += (
            f" + {delivery['extra_type'].replace('_', ' ').title()}"
            f" ({delivery['extra_runs']})"
        )
    if delivery["is_wicket"]:
        result += f" + Wicket: {delivery['wicket_type'] or 'Unknown'}"
    return f"Delivery {index + 1} | {over_ball} | {result}"



import traceback

try:
    sessions = scoring.get_practice_sessions()

except Exception:
    st.error("Failed: get_practice_sessions()")
    st.code(traceback.format_exc())
    st.stop()

try:
    players = scoring.get_players()
except Exception:
    st.error("Failed: get_players()")
    st.code(traceback.format_exc())
    st.stop()

try:
    bowlers = scoring.get_bowlers()
except Exception:
    st.error("Failed: get_bowlers()")
    st.code(traceback.format_exc())
    st.stop()


if not sessions:
    st.warning("No practice sessions found. Create a practice session first.")
    st.stop()
if not players:
    st.warning("No active players found. Add a player first.")
    st.stop()
if not bowlers:
    st.warning("No bowlers found. Add a bowler first.")
    st.stop()

session_labels = {
    row["session_id"]: (
        f"{row['session_label']} | {row['session_date']}"
        if row.get("session_date") else row["session_label"]
    )
    for row in sessions
}
session_ids = list(session_labels)

# Session selector is shared by all four tabs.
selected_session_id = st.selectbox(
    "Practice session",
    options=session_ids,
    format_func=lambda sid: session_labels[sid],
    key="practice_scoring_session_id",
)

try:
    activity = scoring.get_activity_by_session(int(selected_session_id))
except Exception as exc:
    st.error(f"Unable to load practice setup: {exc}")
    st.stop()

setup_saved = activity is not None

# These are four real Streamlit tabs, displayed horizontally on the same page.
tab_setup, tab_scorecard, tab_record, tab_history = st.tabs([
    "1. Practice Setup",
    "2. Live Scorecard" if setup_saved else "2. Live Scorecard 🔒",
    "3. Record Delivery" if setup_saved else "3. Record Delivery 🔒",
    "4. Delivery History" if setup_saved else "4. Delivery History 🔒",
])

# ---------------------------------------------------------------------
# TAB 1: PRACTICE SETUP
with tab_setup:
    st.subheader("Practice Setup")
    # st.write("Choose the practice session, one batter and one bowler.")

    player_options = {p["player_id"]: p["player_name"] for p in players}
    bowler_options = {p["player_id"]: p["player_name"] for p in bowlers}

    existing_batter_id = activity["batter_id"] if activity else None
    existing_bowler_id = activity["bowler_id"] if activity else None

    with st.form("practice_setup_form"):
        batter_ids = list(player_options)
        bowler_ids = list(bowler_options)

        batter_index = (
            batter_ids.index(existing_batter_id)
            if existing_batter_id in batter_ids else 0
        )
        bowler_index = (
            bowler_ids.index(existing_bowler_id)
            if existing_bowler_id in bowler_ids else 0
        )

        

        batter_id = st.selectbox(
            "Batter *",
            options=batter_ids,
            format_func=lambda pid: player_options[pid],
            index=batter_index,
        )
        bowler_id = st.selectbox(
            "Bowler *",
            options=bowler_ids,
            format_func=lambda pid: bowler_options[pid],
            index=bowler_index,
        )

        save_setup = st.form_submit_button(
            "Save Practice Setup",
            type="primary",
            use_container_width=True,
        )

    if save_setup:
        if batter_id == bowler_id:
            st.error("Batter and bowler must be two different players.")
        else:
            try:
                if activity:
                    updated = scoring.update_activity_players(
                        activity["activity_id"], batter_id, bowler_id
                    )
                    if not updated:
                        st.error(
                            "Players cannot be changed after deliveries have "
                            "been recorded. Start a new practice session or "
                            "keep the existing batter and bowler."
                        )
                    else:
                        st.session_state.practice_scoring_active_tab = "scorecard"
                        st.success("Practice setup updated. Other tabs are now enabled.")
                        st.rerun()
                else:
                    scoring.create_activity(
                        selected_session_id, batter_id, bowler_id
                    )
                    st.session_state.practice_scoring_active_tab = "scorecard"
                    st.success("Practice setup saved. Other tabs are now enabled.")
                    st.rerun()
            except Exception as exc:
                st.error(f"Unable to save practice setup: {exc}")

    if activity:
        st.success("Practice setup is saved.")
        st.write(
            f"**Batter:** {player_name(activity['batter_id'], players)}  "
            f" | **Bowler:** {player_name(activity['bowler_id'], bowlers)}"
        )
        st.caption(
            "If deliveries have already been recorded, batter and bowler "
            "cannot be changed for this activity."
        )

if not setup_saved:
    with tab_scorecard:
        st.info("Locked: save Practice Setup first to view the live scorecard.")
    with tab_record:
        st.info("Locked: save Practice Setup first to record a delivery.")
    with tab_history:
        st.info("Locked: save Practice Setup first to view delivery history.")
else:
    # Reload activity after setup changes.
    activity = scoring.get_activity_by_session(selected_session_id)
    activity_id = activity["activity_id"]
    activity_summary = scoring.get_activity_summary(activity_id)
    deliveries = scoring.get_deliveries(activity_id)
    score = scoring.get_scorecard(activity_id)

    # ---------------------------------------------------------------------
    # TAB 2: LIVE SCORECARD
    # ---------------------------------------------------------------------

    with tab_scorecard:
        st.subheader("Live Scorecard")
        st.caption(
            f"Batter: **{activity_summary['batter_name']}**  |  "
            f"Bowler: **{activity_summary['bowler_name']}**"
        )

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Practice score", f"{score['total_runs']}/{score['wickets']}")
        c2.metric("Overs", score["overs"])
        c3.metric("Strike rate", f"{score['strike_rate']:.2f}")
        c4.metric("Bowler figures", f"{score['bowler_wickets']}/{score['bowler_runs']}")

        c5, c6, c7, c8 = st.columns(4)
        c5.metric("Batter runs", score["batter_runs"])
        c6.metric("Balls faced", score["balls_faced"])
        c7.metric("Fours / Sixes", f"{score['fours']} / {score['sixes']}")
        c8.metric("Economy", f"{score['economy']:.2f}")

        st.divider()
        st.markdown("**Extras breakdown**")
        x1, x2, x3, x4 = st.columns(4)
        x1.metric("Wides", score["wides"])
        x2.metric("No balls", score["no_balls"])
        x3.metric("Byes", score["byes"])
        x4.metric("Leg byes", score["leg_byes"])
        st.caption(
            f"Total extras: {score['extras']} | "
            f"Deliveries recorded: {score['delivery_count']} | "
            f"Legal balls: {score['legal_balls']}"
        )

        # ---------------------------------------------------------------------
        # TAB 3: RECORD DELIVERY
        # ---------------------------------------------------------------------

    with tab_record:
        st.subheader("Record Delivery")
        st.caption(
            f"{activity_summary['batter_name']} batting against "
            f"{activity_summary['bowler_name']}"
        )

        extra_options = {
            "None": "NONE",
            "Wide": "WIDE",
            "No Ball": "NO_BALL",
            "Bye": "BYE",
            "Leg Bye": "LEG_BYE",
        }
        wicket_options = {
            "Bowled": "BOWLED",
            "Caught": "CAUGHT",
            "Caught and Bowled": "CAUGHT_AND_BOWLED",
            "LBW": "LBW",
            "Stumped": "STUMPED",
            "Run Out": "RUN_OUT",
            "Hit Wicket": "HIT_WICKET",
            "Retired Hurt": "RETIRED_HURT",
            "Obstructing the Field": "OBSTRUCTING_FIELD",
        }

        with st.form("record_practice_delivery_form", clear_on_submit=True):
            col1, col2, col3 = st.columns(3)
            batter_runs = col1.selectbox("Runs scored by batter", [0, 1, 2, 3, 4, 6])
            extra_label = col2.selectbox("Extra type", list(extra_options))
            extra_runs = col3.number_input(
                "Extra runs", min_value=0, max_value=10, value=0, step=1
            )

            is_wicket = st.checkbox("Wicket on this delivery?", key="is_wicket")
            wicket_label = st.selectbox(
                            "Wicket type",
                            options=wicket_options,
                            index=0,
                            disabled=not is_wicket,
                            key="wicket_type"
                        )

            if not is_wicket:
                    wicket_label = None
            

            with st.expander("Batting technical details (optional)"):
                a, b = st.columns(2)
                shot_type = a.selectbox(
                    "Shot type",
                    ["", "Defensive", "Drive", "Pull", "Cut", "Sweep", "Flick", "Leave", "Other"],
                )
                footwork = b.selectbox(
                    "Footwork", ["", "Front foot", "Back foot", "No movement", "Other"]
                )
                timing = a.selectbox(
                    "Timing", ["", "Excellent", "Good", "Average", "Poor"]
                )
                contact_quality = b.selectbox(
                    "Contact quality", ["", "Middle", "Inside edge", "Outside edge", "Missed"]
                )

            with st.expander("Bowling technical details (optional)"):
                a, b = st.columns(2)
                delivery_type = a.selectbox(
                    "Delivery type",
                    ["", "Fast", "Medium", "Off spin", "Leg spin", "Googly", "Doosra", "Other"],
                )
                variation = b.selectbox(
                    "Variation",
                    ["", "Stock ball", "Yorker", "Bouncer", "Slower ball", "Flighted", "Other"],
                )
                line = a.selectbox(
                    "Line",
                    ["", "Off stump", "Middle stump", "Leg stump", "Outside off", "Wide outside off", "Down leg"],
                )
                length = b.selectbox(
                    "Length", ["", "Yorker", "Full", "Good length", "Short", "Bouncer"]
                )
                bowling_accuracy = a.selectbox(
                    "Accuracy", ["", "On target", "Slightly off", "Wayward"]
                )
                speed = b.number_input(
                    "Speed (optional)", min_value=0.0, max_value=200.0, value=0.0
                )

            comments = st.text_area("Coach / parent observations (optional)")
            submitted = st.form_submit_button(
                "Save Delivery", type="primary", use_container_width=True
            )

        if submitted:
            payload = {
                "batter_runs": batter_runs,
                "extra_type": extra_options[extra_label],
                "extra_runs": extra_runs,
                "is_wicket": is_wicket,
                "wicket_type": wicket_options[wicket_label] if is_wicket else None,
                "shot_type": shot_type or None,
                "footwork": footwork or None,
                "timing": timing or None,
                "contact_quality": contact_quality or None,
                "delivery_type": delivery_type or None,
                "variation": variation or None,
                "line": line or None,
                "length": length or None,
                "bowling_accuracy": bowling_accuracy or None,
                "speed": speed if speed > 0 else None,
                "comments": comments or None,
            }
            try:
                scoring.add_delivery(activity_id, payload)
                st.success("Delivery saved. Scorecard will be recalculated.")
                st.rerun()
            except Exception as exc:
                st.error(f"Unable to save delivery: {exc}")

        # ---------------------------------------------------------------------
        # TAB 4: DELIVERY HISTORY
        # ---------------------------------------------------------------------

    with tab_history:
        st.subheader("Delivery History")

        if not deliveries:
            st.info("No deliveries recorded yet.")
        else:
            history_rows = []
            legal_balls_before = 0
            for index, d in enumerate(deliveries):
                ball_label = (
                    f"{legal_balls_before // 6 + 1}."
                    f"{legal_balls_before % 6 + 1}"
                )
                history_rows.append({
                    "Ball": ball_label,
                    "Batter runs": d["batter_runs"],
                    "Extra": (
                        d["extra_type"].replace("_", " ").title()
                        if d["extra_type"] != "NONE" else "-"
                    ),
                    "Extra runs": d["extra_runs"],
                    "Wicket": "Yes" if d["is_wicket"] else "No",
                    "Wicket type": (d["wicket_type"] or "").replace("_", " ").title(),
                    "Shot": d["shot_type"] or "-",
                    "Delivery": d["delivery_type"] or "-",
                })
                if d["is_legal_ball"]:
                    legal_balls_before += 1

            st.dataframe(
                pd.DataFrame(history_rows),
                use_container_width=True,
                hide_index=True,
            )

            # IDs are values only; user-facing labels do not expose database IDs.
            labels = {}
            legal_balls_before = 0
            for index, d in enumerate(deliveries):
                label = make_delivery_label(d, index, legal_balls_before)
                labels[label] = d
                if d["is_legal_ball"]:
                    legal_balls_before += 1

            selected_label = st.selectbox(
                "Select a delivery to edit or delete",
                list(labels.keys()),
            )
            selected = labels[selected_label]
            delivery_id = selected["delivery_id"]

            extra_options = {
                "None": "NONE", "Wide": "WIDE", "No Ball": "NO_BALL",
                "Bye": "BYE", "Leg Bye": "LEG_BYE",
            }
            wicket_options = {
                "Bowled": "BOWLED", "Caught": "CAUGHT",
                "Caught and Bowled": "CAUGHT_AND_BOWLED", "LBW": "LBW",
                "Stumped": "STUMPED", "Run Out": "RUN_OUT",
                "Hit Wicket": "HIT_WICKET", "Retired Hurt": "RETIRED_HURT",
                "Obstructing the Field": "OBSTRUCTING_FIELD",
            }

            with st.expander("Edit selected delivery"):
                with st.form("edit_practice_delivery_form"):
                    a, b, c = st.columns(3)
                    runs_options = [0, 1, 2, 3, 4, 6]
                    edit_runs = a.selectbox(
                        "Batter runs",
                        runs_options,
                        index=runs_options.index(selected["batter_runs"]),
                    )
                    extra_labels = list(extra_options)
                    current_extra = next(
                        k for k, v in extra_options.items()
                        if v == selected["extra_type"]
                    )
                    edit_extra = b.selectbox(
                        "Extra type", extra_labels,
                        index=extra_labels.index(current_extra),
                    )
                    edit_extra_runs = c.number_input(
                        "Extra runs", min_value=0, max_value=10,
                        value=int(selected["extra_runs"]),
                    )
                    edit_wicket = st.checkbox(
                        "Wicket?", value=bool(selected["is_wicket"])
                    )
                    wicket_labels = list(wicket_options)
                    current_wicket = next(
                        (k for k, v in wicket_options.items()
                         if v == selected["wicket_type"]),
                        wicket_labels[0],
                    )
                    edit_wicket_type = st.selectbox(
                        "Wicket type", wicket_labels,
                        index=wicket_labels.index(current_wicket),
                        disabled=not edit_wicket,
                    )

                    with st.expander("Technical details"):
                        a, b = st.columns(2)
                        edit_shot = a.text_input("Shot type", selected["shot_type"] or "")
                        edit_footwork = b.text_input("Footwork", selected["footwork"] or "")
                        edit_timing = a.text_input("Timing", selected["timing"] or "")
                        edit_contact = b.text_input("Contact quality", selected["contact_quality"] or "")
                        edit_delivery_type = a.text_input("Delivery type", selected["delivery_type"] or "")
                        edit_line = b.text_input("Line", selected["line"] or "")
                        edit_length = a.text_input("Length", selected["length"] or "")
                        edit_variation = b.text_input("Variation", selected["variation"] or "")
                        edit_accuracy = a.text_input("Bowling accuracy", selected["bowling_accuracy"] or "")
                        edit_speed = b.number_input(
                            "Speed", min_value=0.0, max_value=200.0,
                            value=float(selected["speed"] or 0.0),
                        )
                        edit_comments = st.text_area("Comments", selected["comments"] or "")

                    update = st.form_submit_button(
                        "Update Delivery", type="primary"
                    )

                if update:
                    payload = {
                        "batter_runs": edit_runs,
                        "extra_type": extra_options[edit_extra],
                        "extra_runs": edit_extra_runs,
                        "is_wicket": edit_wicket,
                        "wicket_type": wicket_options[edit_wicket_type] if edit_wicket else None,
                        "shot_type": edit_shot or None,
                        "footwork": edit_footwork or None,
                        "timing": edit_timing or None,
                        "contact_quality": edit_contact or None,
                        "delivery_type": edit_delivery_type or None,
                        "line": edit_line or None,
                        "length": edit_length or None,
                        "variation": edit_variation or None,
                        "bowling_accuracy": edit_accuracy or None,
                        "speed": edit_speed if edit_speed > 0 else None,
                        "comments": edit_comments or None,
                    }
                    try:
                        scoring.update_delivery(delivery_id, payload)
                        st.success("Delivery updated. Scorecard recalculated.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Unable to update delivery: {exc}")

            if st.button("Delete selected delivery"):
                try:
                    scoring.delete_delivery(delivery_id)
                    st.success("Delivery deleted. Scorecard recalculated.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Unable to delete delivery: {exc}")
