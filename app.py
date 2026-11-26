import streamlit as st
from src.pipelines.photo_hub import is_valid, save_upload

from src.screens.home_screen import home_screen
from src.screens.student_screen import student_screen
from src.screens.teacher_screen import teacher_screen
from src.components.dialog_auto_enroll import auto_enroll_dialog


def main():
    st.set_page_config(
        page_title='SnapClass - Smart Attendance',
        page_icon="📚",
        layout="wide"
    )

    # Phone upload links open this same Streamlit app in a separate session.
    upload_token = st.query_params.get("upload")
    if upload_token:
        st.title("Send Class Photos")
        if not is_valid(upload_token):
            st.error("This upload link has expired. Ask your teacher to start a new session.")
            st.stop()

        st.caption("Choose photos or take a picture, then tap Upload Photos.")
        camera_photo = st.camera_input("Take a class photo", key="phone_photo_camera")
        uploaded_photos = st.file_uploader(
            "Choose photos", type=["jpg", "jpeg", "png"],
            accept_multiple_files=True, key="phone_photo_files",
        )
        if st.button("Upload Photos", type="primary", width="stretch", key="phone_photo_submit"):
            items = []
            if camera_photo is not None:
                items.append(("camera.jpg", camera_photo.getvalue()))
            items.extend((photo.name, photo.getvalue()) for photo in (uploaded_photos or []))
            if not items:
                st.warning("Take a photo or choose at least one image first.")
            else:
                saved = sum(save_upload(upload_token, name, data) for name, data in items)
                if saved:
                    st.success(f"{saved} photo(s) sent to your teacher.")
                else:
                    st.error("Upload link expired. Ask your teacher to start a new session.")
        st.stop()
    

    # =====================================================
    # LOGIN TYPE
    # =====================================================

    if "login_type" not in st.session_state:
        st.session_state["login_type"] = None

    # =====================================================
    # JOIN CODE
    # =====================================================

    join_code = st.query_params.get("join-code")

    # =====================================================
    # IF JOIN CODE EXISTS
    # =====================================================

    if join_code:

        # ---------------------------------------------
        # Store join code
        # ---------------------------------------------

        if st.session_state.get("pending_join_code") != join_code:
            st.session_state["pending_join_code"] = join_code

        # ---------------------------------------------
        # Force student screen
        # ---------------------------------------------

        if st.session_state["login_type"] != "student":

            st.session_state["login_type"] = "student"

            st.rerun()

    # =====================================================
    # SHOW SCREEN
    # =====================================================

    match st.session_state["login_type"]:

        case "teacher":

            teacher_screen()

        case "student":

            student_screen()

        case None:

            home_screen()

    # =====================================================
    # AUTO ENROLL DIALOG
    # =====================================================

    pending_join_code = st.session_state.get(
        "pending_join_code"
    )

    if (
        pending_join_code
        and st.session_state.get("is_logged_in")
        and st.session_state.get("user_role") == "student"
    ):

        # ---------------------------------------------
        # Prevent dialog from opening repeatedly
        # ---------------------------------------------

        if (
            st.session_state.get("auto_enroll_opened_code")
            != pending_join_code
        ):

            st.session_state[
                "auto_enroll_opened_code"
            ] = pending_join_code

            auto_enroll_dialog(
                pending_join_code
            )


if __name__ == "__main__":
    main()
