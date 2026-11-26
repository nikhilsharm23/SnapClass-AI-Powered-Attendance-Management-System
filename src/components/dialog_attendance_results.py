import streamlit as st

from src.Database.db import create_attendance

ATTENDANCE_IMAGES_KEY = "attendance_images"
VOICE_RESULTS_KEY = "voice_attendance_results"
FACE_REVIEW_KEY = "face_attendance_review"
VOICE_REVIEW_KEY = "voice_attendance_review"


def _clear_results(kind):
    """Clear only the data for the flow whose result is being reviewed."""
    if kind == "voice":
        st.session_state.pop(VOICE_RESULTS_KEY, None)
        st.session_state.pop(VOICE_REVIEW_KEY, None)
    else:
        st.session_state.pop(FACE_REVIEW_KEY, None)
        st.session_state[ATTENDANCE_IMAGES_KEY] = []
        st.session_state.pop("attendance_photo_fingerprints", None)
        st.session_state.pop("dialog_cam", None)
        st.session_state.pop("dialog_upload", None)


def show_attendance_result(df, logs, kind="face"):
    """
    Displays the review table and Discard / Confirm & Save actions.
    kind: "face" or "voice". Determines which data is cleared.
    """
    review_key = FACE_REVIEW_KEY if kind == "face" else VOICE_REVIEW_KEY
    if review_key not in st.session_state:
        st.session_state[review_key] = {
            "df": df.copy(),
            "logs": [dict(log) for log in logs],
            "removed": set(),
        }
    review = st.session_state[review_key]
    df = review["df"]
    logs = review["logs"]

    st.caption("Review attendance before saving.")
    st.dataframe(df, hide_index=True, width="stretch")

    with st.expander("Remove a student from attendance"):
        logs_by_id = {log["student_id"]: log for log in logs}
        for _, row in df.iterrows():
            student_id = row["ID"]
            log = logs_by_id.get(student_id)
            if log is None:
                continue
            removed = student_id in review["removed"]
            if not log.get("is_present") and not removed:
                continue

            name_col, action_col = st.columns([3, 1], vertical_alignment="center")
            with name_col:
                st.write(f"{row['Name']} · {student_id}")
            with action_col:
                label = "Undo" if removed else "Remove"
                if st.button(label, key=f"{kind}_attendance_toggle_{student_id}"):
                    log["is_present"] = removed
                    if removed:
                        review["removed"].discard(student_id)
                        df.loc[df["ID"] == student_id, "Status"] = "Present"
                    else:
                        review["removed"].add(student_id)
                        df.loc[df["ID"] == student_id, "Status"] = "Absent (removed)"
                    st.rerun(scope="fragment")

    c1, c2 = st.columns(2)

    with c1:
        if st.button("Discard", width="stretch", key=f"{kind}_discard"):
            _clear_results(kind)
            st.rerun()

    with c2:
        if st.button(
            "Confirm & Save",
            type="primary",
            width="stretch",
            key=f"{kind}_confirm",
        ):
            try:
                create_attendance(logs)
            except Exception as e:
                print(f"create_attendance failed: {e}")
                st.error("Could not save attendance. Please try again.")
                return

            st.toast("Attendance saved")
            _clear_results(kind)
            st.rerun()


@st.dialog("Review Attendance")
def attendance_result_dialog(df, logs):
    show_attendance_result(df, logs, kind="face")
