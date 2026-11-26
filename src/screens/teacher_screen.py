
import io

import pandas as pd
import streamlit as st
from PIL import Image, ImageOps

from src.ui.base_layout import (
    style_background_dashboard,
    style_base_layout
)
from src.components.header import header_dashboard
from src.components.footer import footer_dashboard
from src.pipelines.face_pipeline import predict_attendance
from src.pipelines.photo_hub import take_uploads
from src.Database.db import (
    check_teacher_exists,
    create_teacher,
    teacher_login,
    get_teacher_subject,
    get_teacher_students,
    get_attendance_for_teacher,
    get_enrolled_students,
    now_iso,
)
from src.components.dialog_attendance_results import (
    attendance_result_dialog
)
from src.components.dialog_create_subject import (
    create_subject_dialog
)
from src.components.subject_card import (
    subject_card
)
from src.components.dialog_share_subject import (
    share_subject_dialog
)
from src.components.dialog_add_photo import (
    add_photos_dialog
)


# =========================================================
# TEACHER SCREEN
# =========================================================

def teacher_screen():

    style_background_dashboard()
    style_base_layout()

    if "teacher_data" in st.session_state:

        teacher_dashboard()

    elif (
        "teacher_login_type" not in st.session_state
        or st.session_state.teacher_login_type == "login"
    ):

        teacher_screen_login()

    elif st.session_state.teacher_login_type == "register":

        teacher_screen_register()


# =========================================================
# TEACHER DASHBOARD
# =========================================================

def teacher_dashboard():

    teacher_data = st.session_state.teacher_data

    c1, c2 = st.columns(
        2,
        vertical_alignment="center",
        gap="xxlarge"
    )

    # -------------------------
    # Header
    # -------------------------

    with c1:

        header_dashboard()

    # -------------------------
    # Welcome + Logout
    # -------------------------

    with c2:

        st.subheader(
            f"Welcome, {teacher_data['name']}"
        )

        if st.button(
            "Logout",
            type="secondary",
            key="teacher_dashboard_logout",
            shortcut="Ctrl+Backspace",
            help="Press Ctrl+Backspace to log out."
        ):

            st.session_state.pop(
                "teacher_data",
                None
            )

            st.session_state.pop(
                "attendance_images",
                None
            )

            st.session_state["is_logged_in"] = False
            st.session_state["user_role"] = None
            st.session_state["current_teacher_tab"] = (
                "take_attendance"
            )

            st.rerun()

    try:
        enrolled_students = get_teacher_students(
            teacher_data["teacher_id"]
        )
        st.metric("Students enrolled in your subjects", len(enrolled_students))
    except Exception:
        enrolled_students = None
        st.metric("Students enrolled in your subjects", "—")
        st.caption("Student list is temporarily unavailable.")

    with st.expander("View student roster"):
        if enrolled_students is None:
            st.info("Could not load the roster right now. Please refresh and try again.")
        elif not enrolled_students:
            st.info("No students are enrolled in your subjects yet.")
        else:
            st.caption("Attendance is available only for students enrolled in the selected subject.")
            st.dataframe(
                [
                    {
                        "Student name": student["name"],
                        "Student ID": student["student_id"],
                        "Enrolled subject(s)": student["subjects"],
                    }
                    for student in enrolled_students
                ],
                hide_index=True,
                width="stretch",
            )

    st.space()

    # =====================================================
    # DEFAULT TAB
    # =====================================================

    if "current_teacher_tab" not in st.session_state:

        st.session_state.current_teacher_tab = (
            "take_attendance"
        )

    # =====================================================
    # TABS
    # =====================================================

    tab1, tab2, tab3 = st.columns(3)

    # -------------------------
    # Take Attendance
    # -------------------------

    with tab1:

        type1 = (
            "primary"
            if st.session_state.current_teacher_tab
            == "take_attendance"
            else "tertiary"
        )

        if st.button(
            "Take Attendance",
            type=type1,
            width="stretch",
            icon=":material/ar_on_you:",
            key="teacher_take_attendance_tab"
        ):

            st.session_state.current_teacher_tab = (
                "take_attendance"
            )

            st.rerun()

    # -------------------------
    # Manage Subjects
    # -------------------------

    with tab2:

        type2 = (
            "primary"
            if st.session_state.current_teacher_tab
            == "manage_subjects"
            else "tertiary"
        )

        if st.button(
            "Manage Subjects",
            type=type2,
            width="stretch",
            icon=":material/book_ribbon:",
            key="teacher_manage_subjects_tab"
        ):

            st.session_state.current_teacher_tab = (
                "manage_subjects"
            )

            st.rerun()

    # -------------------------
    # Attendance Records
    # -------------------------

    with tab3:

        type3 = (
            "primary"
            if st.session_state.current_teacher_tab
            == "attendance_records"
            else "tertiary"
        )

        if st.button(
            "Attendance Records",
            type=type3,
            width="stretch",
            icon=":material/cards_stack:",
            key="teacher_attendance_records_tab"
        ):

            st.session_state.current_teacher_tab = (
                "attendance_records"
            )

            st.rerun()

    st.divider()

    # =====================================================
    # TAB CONTENT
    # =====================================================

    if st.session_state.current_teacher_tab == "take_attendance":

        teacher_tab_take_attendance()

    elif st.session_state.current_teacher_tab == "manage_subjects":

        teacher_tab_manage_subjects()

    elif (
        st.session_state.current_teacher_tab
        == "attendance_records"
    ):

        teacher_tab_attendance_records()

    footer_dashboard()


# =========================================================
# FACE ANALYSIS HELPERS
# =========================================================

def scan_classroom_photos(images, enrolled_ids=None):
    """Return detected student IDs with photo sources and total detected faces."""
    found = {}
    detected_faces = 0
    for idx, img in enumerate(images, start=1):
        present, _, face_count = predict_attendance(
            img,
            upsample=1,
            allowed_student_ids=enrolled_ids,
        )
        detected_faces += face_count
        for sid in present:
            found.setdefault(sid, []).append(f"Photo {idx}")
    return found, detected_faces


def build_attendance(enrolled, found, subject_id):
    """Builds the UI table and attendance_logs. Each scan uses one timestamp."""
    timestamp = now_iso()

    results, logs = [], []
    for node in enrolled:
        s = node["students"]
        sources = found.get(s["student_id"], [])
        present = bool(sources)

        results.append({
            "Name": s["name"],
            "ID": s["student_id"],
            "Sources": ", ".join(sources) if present else "-",
            "Status": "✅ Present" if present else "❌ Absent",
        })
        logs.append({
            "student_id": s["student_id"],
            "subject_id": subject_id,
            "timestamp": timestamp,
            "is_present": present,
        })

    return pd.DataFrame(results), logs


def build_records_table(records):
    rows = []
    for r in records:
        subj = r.get("subjects") or {}
        ts = r.get("timestamp")
        rows.append({
            "session": ts,
            "when": ts,
            "Subject": subj.get("name", "-"),
            "Subject Code": subj.get("subject_code", "-"),
            "present": bool(r.get("is_present")),
        })

    df = pd.DataFrame(rows)
    if df.empty:
        return df

    df["when"] = pd.to_datetime(df["when"], errors="coerce", utc=True).dt.tz_convert("Asia/Kolkata")
    df = df.dropna(subset=["when"])
    if df.empty:
        return df

    summary = df.groupby(
        ["session", "when", "Subject", "Subject Code"], as_index=False
    ).agg(
        Present=("present", "sum"),
        Total=("present", "count"),
    )

    summary["Time"] = summary["when"].dt.strftime("%d %b %Y, %I:%M %p")
    summary["Attendance"] = (
        summary["Present"].astype(int).astype(str)
        + " / "
        + summary["Total"].astype(str)
        + " Students"
    )

    return summary.sort_values("when", ascending=False)[
        ["Time", "Subject", "Subject Code", "Attendance"]
    ]


# =========================================================
# TAKE ATTENDANCE
# =========================================================

def teacher_tab_take_attendance():

    teacher_id = st.session_state.teacher_data["teacher_id"]

    st.header("Take AI Attendance")

    # =====================================================
    # INITIALIZE PHOTOS
    # =====================================================

    if "attendance_images" not in st.session_state:

        st.session_state.attendance_images = []

    # =====================================================
    # GET SUBJECTS
    # =====================================================

    try:
        subjects = get_teacher_subject(teacher_id)
    except Exception:
        st.error("Could not load your subjects right now. Please refresh and try again.")
        return

    if not subjects:

        st.warning(
            "You haven't created any subjects yet! "
            "Please create one to begin!"
        )

        return

    # =====================================================
    # SUBJECT OPTIONS
    # =====================================================

    subject_options = {
        f"{s['name']} - {s['subject_code']}":
        s["subject_id"]
        for s in subjects
    }

    # =====================================================
    # SUBJECT + ADD PHOTOS
    # =====================================================

    col1, col2 = st.columns(
        [3, 1],
        vertical_alignment="bottom"
    )

    with col1:

        selected_subject_label = st.selectbox(
            "Select Subject",
            options=list(subject_options.keys())
        )

    with col2:

        if st.button(
            "Add Photos",
            type="primary",
            icon=":material/photo_prints:",
            width="stretch"
        ):

            add_photos_dialog()

    selected_subject_id = (
        subject_options[selected_subject_label]
    )

    if st.session_state.get("attendance_subject_id") != selected_subject_id:
        st.session_state.attendance_images = []
        st.session_state.pop("attendance_photo_fingerprints", None)
        st.session_state.pop("dialog_cam", None)
        st.session_state.pop("dialog_upload", None)
        st.session_state.attendance_subject_id = selected_subject_id

    if st.button(
        "Import photos sent from phone",
        key=f"import_phone_photos_{selected_subject_id}",
        width="stretch",
    ):
        try:
            phone_photos = take_uploads(selected_subject_id)
            for _, photo_bytes in phone_photos:
                image = ImageOps.exif_transpose(Image.open(io.BytesIO(photo_bytes))).convert("RGB")
                image.load()
                st.session_state.attendance_images.append(image)
        except Exception:
            st.error("Could not import phone photos. Please try again.")
        else:
            if phone_photos:
                st.success(f"Imported {len(phone_photos)} photo(s).")
            else:
                st.info("No phone photos are waiting for this subject.")
        st.rerun()

    # =====================================================
    # ADDED PHOTOS
    # =====================================================

    st.divider()

    if st.session_state.attendance_images:

        st.header("Added Photos")

        gallery_cols = st.columns(4)

        for idx, img in enumerate(
            st.session_state.attendance_images
        ):

            with gallery_cols[idx % 4]:

                st.image(
                    img,
                    width="stretch",
                    caption=f"Photo {idx + 1}"
                )

        has_photos = bool(
            st.session_state.attendance_images
        )

        c1, c2, c3 = st.columns(3)

        # =================================================
        # CLEAR PHOTOS
        # =================================================

        with c1:

            if st.button(
                "Clear all photos",
                width="stretch",
                type="tertiary",
                icon=":material/delete:",
                disabled=not has_photos
            ):

                st.session_state.attendance_images = []
                st.session_state.pop("attendance_photo_fingerprints", None)
                st.session_state.pop("dialog_cam", None)
                st.session_state.pop("dialog_upload", None)

                st.rerun()

        # =================================================
        # FACE ANALYSIS
        # =================================================

        with c2:

            if st.button(
                "Run Face Analysis",
                width="stretch",
                type="secondary",
                icon=":material/analytics:",
                disabled=not has_photos
            ):

                try:
                    with st.spinner("Scanning classroom photos..."):
                        enrolled = get_enrolled_students(selected_subject_id)
                        if enrolled:
                            enrolled_ids = {
                                node["students"]["student_id"]
                                for node in enrolled
                                if node.get("students")
                            }
                            found, detected_faces = scan_classroom_photos(
                                st.session_state.attendance_images,
                                enrolled_ids=enrolled_ids,
                            )
                        else:
                            enrolled_ids = set()
                            found, detected_faces = {}, 0
                except Exception:
                    st.error("Could not complete the attendance scan. Please try again.")
                    return

                if not enrolled:

                    st.warning(
                        "No students are enrolled in this course."
                    )

                else:

                    matched_enrolled = set(found) & enrolled_ids

                    st.info(
                        f"Detected {detected_faces} face(s); matched "
                        f"{len(matched_enrolled)} enrolled student(s). Review the result before saving."
                    )

                    if detected_faces == 0:
                        st.warning(
                            "No faces were detected. Try a brighter, closer, sharper photo "
                            "with faces clearly visible."
                        )
                    elif not matched_enrolled:
                        st.warning(
                            "Faces were detected, but none matched enrolled profiles. "
                            "Check enrollment photos and face visibility before saving."
                        )

                    df, logs = build_attendance(
                        enrolled,
                        found,
                        selected_subject_id
                    )

                    st.session_state.pop("face_attendance_review", None)
                    attendance_result_dialog(df, logs)

        # =================================================
        # VOICE ATTENDANCE
        # =================================================

        with c3:

            if st.button(
                "Use Voice Attendance",
                type="primary",
                width="stretch",
                icon=":material/mic:"
            ):

                from src.components.dialog_voice_attendance import voice_attendance_dialog
                voice_attendance_dialog(selected_subject_id)


# =========================================================
# MANAGE SUBJECTS
# =========================================================

def teacher_tab_manage_subjects():

    teacher_data = st.session_state.get(
        "teacher_data"
    )

    # -------------------------
    # Check Teacher Session
    # -------------------------

    if not teacher_data:

        st.error(
            "Teacher session not found."
        )

        return

    teacher_id = teacher_data.get(
        "teacher_id"
    )

    if not teacher_id:

        st.error(
            "Teacher ID not found."
        )

        return

    # =====================================================
    # HEADER
    # =====================================================

    col1, col2 = st.columns(2)

    with col1:

        st.header(
            "Manage Subjects",
            width="stretch"
        )

    with col2:

        if st.button(
            "Create New Subject",
            width="stretch",
            key="create_new_subject_button"
        ):

            create_subject_dialog(
                teacher_id
            )

    st.divider()

    # =====================================================
    # GET SUBJECTS
    # =====================================================

    try:

        subjects = get_teacher_subject(
            teacher_id
        )

    except Exception as e:

        st.error(
            f"Unable to load subjects: {e}"
        )

        return

    # =====================================================
    # DISPLAY SUBJECTS
    # =====================================================

    if subjects:

        for sub in subjects:

            subject_name = sub.get(
                "name",
                "Unknown Subject"
            )

            subject_code = sub.get(
                "subject_code",
                "N/A"
            )

            section = sub.get(
                "section",
                "N/A"
            )

            total_students = sub.get(
                "total_students",
                0
            )

            total_classes = sub.get(
                "total_classes",
                0
            )

            stats = [
                (
                    "👥",
                    "Students",
                    total_students
                ),
                (
                    "📅",
                    "Classes",
                    total_classes
                )
            ]

            # =================================================
            # SHARE BUTTON
            # =================================================

            def share_btn(
                name=subject_name,
                code=subject_code,
                subject_id=sub.get("subject_id"),
            ):

                if st.button(
                    f"Share Code: {name}",
                    key=f"share_subject_{subject_id or code}",
                    icon=":material/share:"
                ):

                    share_subject_dialog(
                        name,
                        code,
                        subject_id,
                    )

            # =================================================
            # SUBJECT CARD
            # =================================================

            subject_card(
                name=subject_name,
                code=subject_code,
                section=section,
                stats=stats,
                footer_callback=share_btn
            )

    else:

        st.info(
            "NO SUBJECTS FOUND. CREATE ONE ABOVE."
        )


# =========================================================
# ATTENDANCE RECORDS
# =========================================================

def teacher_tab_attendance_records():

    st.header(
        "Attendance Records"
    )

    teacher_id = st.session_state.teacher_data["teacher_id"]

    try:
        df = build_records_table(get_attendance_for_teacher(teacher_id))
    except Exception:
        st.error("Could not load attendance records right now. Please refresh and try again.")
        return

    if df.empty:

        st.info(
            "There are no attendance records yet."
        )

        return

    st.dataframe(
        df,
        width="stretch",
        hide_index=True
    )


# =========================================================
# TEACHER LOGIN
# =========================================================

def login_teacher(
    username,
    password
):

    if not username or not password:

        return False

    teacher = teacher_login(
        username,
        password
    )

    if teacher:

        st.session_state["user_role"] = "teacher"

        st.session_state["teacher_data"] = teacher

        st.session_state["is_logged_in"] = True

        st.session_state[
            "current_teacher_tab"
        ] = "take_attendance"

        return True

    return False


# =========================================================
# TEACHER LOGIN SCREEN
# =========================================================

def teacher_screen_login():

    c1, c2 = st.columns(
        2,
        vertical_alignment="center",
        gap="xxlarge"
    )

    # -------------------------
    # Header
    # -------------------------

    with c1:

        header_dashboard()

    # -------------------------
    # Back Button
    # -------------------------

    with c2:

        if st.button(
            "Go back to home",
            type="secondary",
            key="teacher_login_back_button",
            shortcut="Ctrl+Backspace"
        ):

            st.session_state[
                "login_type"
            ] = None

            st.session_state[
                "teacher_login_type"
            ] = "login"

            st.rerun()

    # =====================================================
    # LOGIN FORM
    # =====================================================

    st.header(
        "Login using password",
        text_alignment="center"
    )

    st.space()
    st.space()

    teacher_username = st.text_input(
        "Enter Your Username",
        placeholder="nikhil_sharma",
        key="teacher_login_username"
    )

    teacher_pass = st.text_input(
        "Enter Your Password",
        type="password",
        placeholder="Enter Your Password",
        key="teacher_login_password"
    )

    st.divider()

    btnc1, btnc2 = st.columns(2)

    # -------------------------
    # Login
    # -------------------------

    with btnc1:

        if st.button(
            "Login",
            icon="🔐",
            shortcut="control+enter",
            width="stretch",
            key="teacher_login_button"
        ):

            if login_teacher(
                teacher_username,
                teacher_pass
            ):

                st.toast(
                    "Welcome back!",
                    icon="👋"
                )

                st.rerun()

            else:

                st.error(
                    "Invalid username and password combo"
                )

    # -------------------------
    # Register
    # -------------------------

    with btnc2:

        if st.button(
            "Register Instead",
            type="primary",
            icon="🔐",
            width="stretch",
            key="teacher_register_button"
        ):

            st.session_state[
                "teacher_login_type"
            ] = "register"

            st.rerun()

    footer_dashboard()


# =========================================================
# REGISTER TEACHER
# =========================================================

def register_teacher(
    teacher_username,
    teacher_name,
    teacher_pass,
    teacher_pass_confirm
):

    if (
        not teacher_username
        or not teacher_name
        or not teacher_pass
    ):

        return (
            False,
            "All Fields are Required!"
        )

    # -------------------------
    # Confirm the password before calling the database.
    # -------------------------

    if len(teacher_pass.encode("utf-8")) > 72:

        return (False, "Password must be 72 bytes or fewer.")

    if teacher_pass != teacher_pass_confirm:

        return (
            False,
            "Password doesn't match"
        )

    # -------------------------
    # Check Existing Username
    # -------------------------

    try:

        if check_teacher_exists(
            teacher_username
        ):

            return (
                False,
                "Username already taken"
            )

    except Exception as e:

        print(f"check_teacher_exists failed: {e}")

        return (
            False,
            "Unable to check username."
        )

    # -------------------------
    # Create Teacher
    # -------------------------

    try:

        create_teacher(
            teacher_username,
            teacher_pass,
            teacher_name
        )

        return (
            True,
            "Successfully Created! Login Now"
        )

    except Exception as e:

        print(f"create_teacher failed: {e}")

        return (
            False,
            "Unexpected Error while creating account!"
        )


# =========================================================
# TEACHER REGISTER SCREEN
# =========================================================

def teacher_screen_register():

    c1, c2 = st.columns(
        2,
        vertical_alignment="center",
        gap="xxlarge"
    )

    # -------------------------
    # Header
    # -------------------------

    with c1:

        header_dashboard()

    # -------------------------
    # Back Button
    # -------------------------

    with c2:

        if st.button(
            "Go back to home",
            type="secondary",
            key="teacher_register_back_button",
            shortcut="Ctrl+Backspace"
        ):

            st.session_state[
                "login_type"
            ] = None

            st.session_state[
                "teacher_login_type"
            ] = "login"

            st.rerun()

    # =====================================================
    # REGISTER FORM
    # =====================================================

    st.header(
        "Register Your Teacher Profile",
        text_alignment="center"
    )

    st.space()
    st.space()

    teacher_username = st.text_input(
        "Enter Your Username",
        placeholder="@nikhil_sharma",
        key="teacher_register_username"
    )

    teacher_name = st.text_input(
        "Enter Your Name",
        placeholder="Nikhil Sharma",
        key="teacher_register_name"
    )

    teacher_pass = st.text_input(
        "Enter Your Password",
        type="password",
        placeholder="Enter Your Password",
        key="teacher_register_password"
    )

    teacher_pass_confirm = st.text_input(
        "Confirm Your Password",
        type="password",
        placeholder="Enter Your Password",
        key="teacher_register_password_confirm"
    )

    st.divider()

    btnc1, btnc2 = st.columns(2)

    # -------------------------
    # Register
    # -------------------------

    with btnc1:

        if st.button(
            "Register Now",
            icon="🔐",
            shortcut="control+enter",
            width="stretch",
            key="teacher_register_now_button"
        ):

            success, message = register_teacher(
                teacher_username,
                teacher_name,
                teacher_pass,
                teacher_pass_confirm
            )

            if success:

                st.success(
                    message
                )

                st.session_state[
                    "teacher_login_type"
                ] = "login"

                st.rerun()

            else:

                st.error(
                    message
                )

    # -------------------------
    # Login Instead
    # -------------------------

    with btnc2:

        if st.button(
            "Login Instead",
            type="primary",
            icon="🔐",
            width="stretch",
            key="teacher_login_instead_button"
        ):

            st.session_state[
                "teacher_login_type"
            ] = "login"

            st.rerun()

    footer_dashboard()
