import streamlit as st

from src.Database.db import (
    enroll_student_to_subject,
    find_subject,
    is_enrolled,
    normalize_code,
)


@st.dialog("Enroll in Subject")
def enroll_dialog():
    st.caption("Enter the subject code provided by your teacher.")

    join_code = st.text_input(
        "Subject Code",
        placeholder="Eg. CS101",
        key="enroll_code_input",
    )

    if st.button("Enroll now", type="primary", width="stretch", key="enroll_now_btn"):
        code = normalize_code(join_code or "")
        if not code:
            st.warning("Enter a subject code.")
            return

        student = st.session_state.get("student_data")
        if not student:
            st.error("Please log in first.")
            return

        try:
            subject = find_subject(code)
            already_enrolled = (
                is_enrolled(subject["subject_id"], student["student_id"])
                if subject
                else False
            )
        except Exception:
            st.error("Could not check the subject right now. Please try again.")
            return
        if not subject:
            st.error("No subject was found with that code.")
            return

        if already_enrolled:
            st.warning("You are already enrolled in this subject.")
            return

        try:
            enroll_student_to_subject(student["student_id"], subject["subject_id"])
        except Exception as e:
            print(f"enroll failed: {e}")
            st.error("Enrollment failed. Please try again later.")
            return

        # The success message appears on the student dashboard (shown in student_screen.py).
        st.session_state["enroll_success"] = f"{subject['name']} successfully enrolled!"
        st.rerun()
