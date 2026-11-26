

import pandas as pd
import streamlit as st

from src.components.dialog_attendance_results import show_attendance_result
from src.Database.db import (
    get_enrolled_students,
    get_enrolled_voice_candidates,
    now_iso,
)
from src.pipelines.voice_pipeline import process_bulk_audio

RESULTS_KEY = "voice_attendance_results"


def _build_voice_attendance(enrolled, detected, candidates, subject_id):
    """
    Builds both the UI table and attendance_logs.
    Each analysis uses one timestamp. Absent students also receive logs (is_present=False).
    """
    timestamp = now_iso()

    rows, logs = [], []
    for node in enrolled:
        s = node["students"]
        sid = s["student_id"]
        score = detected.get(sid)
        present = score is not None
        has_profile = sid in candidates

        if present:
            source = f"Voice ({score:.2f})"
        elif not has_profile:
            source = "No voice profile"
        else:
            source = "-"

        rows.append({
            "Name": s["name"],
            "ID": sid,
            "Source": source,
            "Status": "✅ Present" if present else "❌ Absent",
        })

        logs.append({
            "student_id": sid,
            "subject_id": subject_id,
            "timestamp": timestamp,
            "is_present": present,
        })

    return pd.DataFrame(rows), logs


@st.dialog("Voice Attendance")
def voice_attendance_dialog(subject_id):
    st.caption(
        "Ask students to say 'I am present', then record one audio clip. "
        "AI will identify them."
    )

    audio = st.audio_input("Record classroom audio", key="voice_att_audio")

    if st.button("Analyze Audio", type="primary", width="stretch", key="voice_att_analyze"):
        # Clear previous results to avoid showing stale data.
        st.session_state.pop(RESULTS_KEY, None)
        st.session_state.pop("voice_attendance_review", None)

        if audio is None:
            st.warning("Please record audio first.")
            return

        with st.spinner("Processing audio..."):
            enrolled = get_enrolled_students(subject_id)

            if not enrolled:
                st.warning("No students are enrolled in this course.")
                return

            candidates = get_enrolled_voice_candidates(subject_id)

            if not candidates:
                st.error("No enrolled students have a voice profile.")
                return

            detected, skipped = process_bulk_audio(
                audio.getvalue(),
                candidates
            )

            if detected is None:
                st.warning("No usable speech was found. Please record students speaking clearly and try again.")
                return

        if skipped:
            st.warning(
                f"{skipped} audio segments could not be processed. "
                "The results may be incomplete."
            )

        df, logs = _build_voice_attendance(
            enrolled,
            detected,
            candidates,
            subject_id
        )

        st.session_state[RESULTS_KEY] = {
            "subject_id": subject_id,
            "df": df,
            "logs": logs,
        }

    saved = st.session_state.get(RESULTS_KEY)

    if saved and saved["subject_id"] == subject_id:
        st.divider()

        # Handle voice results with the voice result type.
        show_attendance_result(
            saved["df"],
            saved["logs"],
            kind="voice"
        )
