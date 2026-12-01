
import streamlit as st
import pandas as pd


def dataframe_pagination(
    df: pd.DataFrame,
    key: str,
    page_size: int = 10,
    hide_columns: list = None,
    use_container_width: bool = True
):
    """
    Reusable Streamlit DataFrame pagination.

    Parameters:
        df: DataFrame to display
        key: Unique key for each page/table
        page_size: Number of records per page
        hide_columns: Columns to hide from UI
        use_container_width: Expand dataframe width
    """

    if df is None or df.empty:
        return pd.DataFrame() if df is None else df.copy()
        return

    hide_columns = hide_columns or []

    # Remove hidden columns only from display
    display_df = df.drop(
        columns=hide_columns,
        errors="ignore"
    )

    total_records = len(display_df)
    total_pages = max(
        1,
        (total_records + page_size - 1) // page_size
    )

    # Initialize page state
    page_key = f"{key}_page"

    if page_key not in st.session_state:
        st.session_state[page_key] = 1

    # Keep page number within valid range
    st.session_state[page_key] = min(
        max(1, st.session_state[page_key]),
        total_pages
    )

    current_page = st.session_state[page_key]

    # Calculate record range
    start_index = (current_page - 1) * page_size
    end_index = min(
        start_index + page_size,
        total_records
    )

    # Display dataframe
    paginated_df = display_df.iloc[
        start_index:end_index
    ]

    st.dataframe(
        paginated_df,
        use_container_width=use_container_width,
        hide_index=True
    )

    # Pagination controls
    col1, col2, col3, col4 = st.columns([1,1, 0.1, 0.1])

    with col1:
            st.caption(
                f"Page {current_page} of {total_pages}"
            )

    with col2:
            st.caption(
                f"-Records {start_index + 1}-{end_index} of {total_records}"
            )
    
    with col3:
        if st.button(
            "<",
            key=f"{key}_previous",
            disabled=current_page == 1
        ):
            st.session_state[page_key] -= 1
            st.rerun()

    with col4:
            if st.button(
                ">",
                key=f"{key}_next",
                disabled=current_page == total_pages
            ):
                st.session_state[page_key] += 1
                st.rerun()

    # IMPORTANT: Return the current page DataFrame
    return df.iloc[start_index:end_index].copy()



def paginate_dataframe(
    df: pd.DataFrame,
    key: str,
    page_size: int = 10
):
    """Return records for the current page without displaying controls."""

    if df is None or df.empty:
        return pd.DataFrame() if df is None else df.copy()

    if page_size < 1:
        raise ValueError("Page size must be greater than zero.")

    total_records = len(df)

    total_pages = max(
        1,
        (total_records + page_size - 1) // page_size
    )

    page_key = f"{key}_page"

    if page_key not in st.session_state:
        st.session_state[page_key] = 1

    st.session_state[page_key] = min(
        max(1, st.session_state[page_key]),
        total_pages
    )

    current_page = st.session_state[page_key]

    start_index = (current_page - 1) * page_size
    end_index = min(start_index + page_size, total_records)

    return df.iloc[start_index:end_index].copy()


def pagination_controls(
    df: pd.DataFrame,
    key: str,
    page_size: int = 10
):
    """Display pagination controls below the DataFrame."""

    if df is None or df.empty:
        return

    total_records = len(df)

    total_pages = max(
        1,
        (total_records + page_size - 1) // page_size
    )

    page_key = f"{key}_page"
    current_page = st.session_state.get(page_key, 1)

    start_index = (current_page - 1) * page_size
    end_index = min(start_index + page_size, total_records)

    col1, col2, col3, col4 = st.columns([1,1, 0.1, 0.1])
    with col1:
            st.caption(
                f"Page {current_page} of {total_pages}"
            )

    with col2:
            st.caption(
                f"Records {start_index + 1}-{end_index} of {total_records}"
            )
    
    with col3:
        if st.button(
            "<",
            key=f"{key}_previous",
            disabled=current_page == 1
        ):
            st.session_state[page_key] -= 1
            st.rerun()

    with col4:
            if st.button(
                ">",
                key=f"{key}_next",
                disabled=current_page == total_pages
            ):
                st.session_state[page_key] += 1
                st.rerun()
    