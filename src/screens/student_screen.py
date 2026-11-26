import numpy as np
import streamlit as st
from PIL import Image, ImageOps

from src.components.dialog_enroll import enroll_dialog
from src.components.footer import footer_dashboard
from src.components.header import header_dashboard
from src.components.subject_card import subject_card
from src.Database.db import (
    create_student,
    get_student_attendance,
    get_student_by_id,
    get_student_subjects,
    unenroll_student_to_subject,
)
from src.pipelines.face_pipeline import get_face_embeddings, get_known_faces, predict_attendance
from src.ui.base_layout import style_background_dashboard, style_base_layout

SESSION_KEYS_TO_CLEAR = (
    "student_data",
    "teacher_data",
    "is_logged_in",
    "user_role",
    "pending_join_code",
    "auto_enroll_opened_code",
    "show_student_registration",
    "student_registration_image",
    "enroll_success",
)


def _login(student):
    st.session_state.student_data = {"student_id": student["student_id"], "name": student["name"]}
    st.session_state.is_logged_in = True
    st.session_state.user_role = "student"
    st.toast(f"Welcome {student['name']}")
    st.rerun()


def _logout():
    for key in SESSION_KEYS_TO_CLEAR:
        st.session_state.pop(key, None)
    st.session_state.login_type = None
    st.query_params.clear()
    st.rerun()


def _cancel_registration():
    st.session_state.show_student_registration = False
    st.session_state.pop("student_registration_image", None)
    st.session_state.pop("student_face_camera", None)


def _stats_map(logs):
    buckets = {}
    for log in logs:
        sid = log["subject_id"]
        key = log.get("timestamp")
        bucket = buckets.setdefault(sid, {"total": set(), "attended": set()})
        if key:
            bucket["total"].add(key)
            if log.get("is_present"):
                bucket["attended"].add(key)
    return {sid: {"total": len(b["total"]), "attended": len(b["attended"])} for sid, b in buckets.items()}


def _unenroll_button(student_id, subject_id, subject_name):
    if st.button(
        "Unenroll from this course",
        type="tertiary",
        width="stretch",
        icon=":material/delete_forever:",
        key=f"unenroll_{subject_id}",
    ):
        unenroll_student_to_subject(student_id, subject_id)
        st.toast(f"Unenrolled from {subject_name}")
        st.rerun()


def _student_dashboard(student):
    student_id = student["student_id"]

    c1, c2 = st.columns(2, vertical_alignment="center", gap="xxlarge")
    with c1:
        header_dashboard()
    with c2:
        st.subheader(f"Welcome, {student['name']}")
        if st.button("Logout", type="secondary", key="student_dashboard_logout", shortcut="Ctrl+Backspace", help="Press Ctrl+Backspace to log out."):
            _logout()

    st.space()

    if msg := st.session_state.pop("enroll_success", None):
        st.success(msg)

    c1, c2 = st.columns(2)
    with c1:
        st.header("Your Enrolled Subjects")
    with c2:
        if st.button("Enroll in Subject", type="primary", width="stretch", key="open_enroll_dialog"):
            enroll_dialog()

    st.divider()

    try:
        with st.spinner("Loading your enrolled subjects..."):
            subjects = get_student_subjects(student_id)
            stats = _stats_map(get_student_attendance(student_id))
    except Exception:
        st.error("Could not load your subjects right now. Please refresh and try again.")
        footer_dashboard()
        return

    if not subjects:
        st.info("You are not enrolled in any subjects yet.")

    cols = st.columns(2)
    for i, node in enumerate(subjects):
        sub = node.get("subjects")
        if not sub:
            continue
        sid = sub["subject_id"]
        s = stats.get(sid, {"total": 0, "attended": 0})

        with cols[i % 2]:
            subject_card(
                name=sub["name"],
                code=sub["subject_code"],
                section=sub["section"],
                stats=[("📅", "Total", s["total"]), ("✅", "Attended", s["attended"])],
                render_footer=lambda sid=sid, name=sub["name"]: _unenroll_button(student_id, sid, name),
            )

    footer_dashboard()


def _face_login_view():
    st.subheader("Login using Face Recognition")

    photo = st.camera_input("Position your face in center", key="student_face_camera")
    if not photo:
        return

    image = ImageOps.exif_transpose(Image.open(photo)).convert("RGB")

    try:
        with st.spinner("AI is scanning..."):
            present, _, num_faces = predict_attendance(image)
    except Exception:
        st.error("Face recognition is temporarily unavailable. Please refresh and try again.")
        return

    if num_faces == 0:
        st.warning("Face not found. Please position your face properly.")
        return
    if num_faces > 1:
        st.warning("Multiple faces found. Make sure only one person is visible.")
        return

    if not present:
        st.session_state.student_registration_image = np.array(image)
        st.session_state.show_student_registration = True
        st.rerun()

    try:
        student = get_student_by_id(next(iter(present)))
    except Exception:
        st.error("Could not verify your profile right now. Please try again.")
        return
    if not student:
        st.warning("Student record not found in database.")
        return

    _login(student)


def _create_account(name, audio):
    name = name.strip()
    if not name:
        st.warning("Please enter your name.")
        return

    img = st.session_state.get("student_registration_image")
    if img is None:
        st.error("Registration image not found. Please capture your face again.")
        return

    with st.spinner("Creating student profile..."):
        try:
            encodings = get_face_embeddings(img)
        except Exception:
            st.error("Face processing is temporarily unavailable. Please try again later.")
            return
        if not encodings:
            st.error("Couldn't capture your facial features. Please try again.")
            return

        voice_emb = None
        if audio is not None:
            from src.pipelines.voice_pipeline import get_voice_embedding
            voice_emb = get_voice_embedding(audio.getvalue())

        try:
            rows = create_student(name, face_embedding=encodings[0].tolist(), voice_embedding=voice_emb)
        except Exception as e:
            print(f"create_student failed: {e}")
            st.error("Registration failed. Please try again later.")
            return

    if not rows:
        st.error("Student profile could not be created.")
        return

    get_known_faces.clear()  # Match the new face immediately.

    st.session_state.show_student_registration = False
    st.session_state.pop("student_registration_image", None)
    _login(rows[0])


def _registration_view():
    with st.container(border=True):
        st.header("Register Your Profile")
        st.write("Your face was not found in our database. Create a new student profile.")

        name = st.text_input("Enter Your Name", placeholder="E.g. Nikhil Sharma", key="student_registration_name")

        st.subheader("Optional: Voice Enrollment")
        st.info("Enroll your voice if you want to use voice-based attendance.")
        audio = st.audio_input(
            "Record a short phrase like: I am present, My name is Nikhil",
            key="student_voice_input",
        )

        c1, c2 = st.columns(2)
        with c1:
            create_clicked = st.button(
                "Create Account", type="primary", width="stretch", key="create_student_account_btn"
            )
        with c2:
            st.button(
                "Cancel Registration",
                width="stretch",
                key="cancel_student_registration_btn",
                on_click=_cancel_registration,
            )

        if create_clicked:
            _create_account(name, audio)


def student_screen():
    style_background_dashboard()
    style_base_layout()

    if st.session_state.get("student_data"):
        _student_dashboard(st.session_state.student_data)
        return

    c1, c2 = st.columns(2, vertical_alignment="center", gap="xxlarge")
    with c1:
        header_dashboard()
    with c2:
        if st.button("Go back to Home", type="secondary", key="student_login_back_btn", shortcut="Ctrl+Backspace"):
            st.query_params.clear()
            st.session_state.pop("pending_join_code", None)
            st.session_state.show_student_registration = False
            st.session_state.login_type = None
            st.rerun()

    st.space()

    if st.session_state.get("show_student_registration"):
        _registration_view()
    else:
        _face_login_view()

    st.space()
    footer_dashboard()
