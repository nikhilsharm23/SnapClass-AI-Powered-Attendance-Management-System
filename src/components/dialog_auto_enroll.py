import streamlit as st

from src.Database.db import (
    enroll_student_to_subject,
    find_subject,
    is_enrolled,
    normalize_code,
)


def _close_join_dialog():
    st.query_params.clear()
    st.session_state.pop("pending_join_code", None)
    st.session_state.pop("auto_enroll_opened_code", None)
    st.rerun()


@st.dialog("Quick Enrollment")
def auto_enroll_dialog(subject_code):
    student = st.session_state.get("student_data")
    if not student:
        st.error("Please log in before joining a subject.")
        return

    student_id = student["student_id"]
    try:
        subject = find_subject(normalize_code(subject_code or ""))
        already_enrolled = (
            is_enrolled(subject["subject_id"], student_id) if subject else False
        )
    except Exception:
        st.error("Could not check this enrollment right now. Please try again.")
        if st.button("Close", key="auto_enroll_close_error"):
            _close_join_dialog()
        return
    if not subject:
        st.error("Subject code not found.")
        if st.button("Close", key="auto_enroll_close_invalid"):
            _close_join_dialog()
        return

    if already_enrolled:
        st.info("You're already enrolled!")
        if st.button("Got it!", key="auto_enroll_close_existing"):
            _close_join_dialog()
        return

    st.markdown(f"Would you like to enroll in **{subject['name']}**?")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("No thanks", key="auto_enroll_decline"):
            _close_join_dialog()

    with col2:
        if st.button(
            "Yes, enroll me",
            type="primary",
            width="stretch",
            key="auto_enroll_confirm",
        ):
            try:
                enroll_student_to_subject(student_id, subject["subject_id"])
            except Exception:
                st.error("Enrollment failed. Please try again.")
                return

            st.session_state["enroll_success"] = f"Successfully joined {subject['name']}."
            _close_join_dialog()
