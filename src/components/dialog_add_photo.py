import hashlib
import io

import streamlit as st
from PIL import Image, ImageOps




@st.dialog("Capture or upload photos")
def add_photos_dialog():
    st.write('Add classroom photos to scan for attendance')

    if 'photo_tab' not in st.session_state:
        st.session_state.photo_tab = 'camera'

    t1, t2 = st.columns(2)

    with t1:
        type_camera = "primary" if st.session_state.photo_tab == 'camera' else 'tertiary'
        if st.button('Camera', type=type_camera, width='stretch'):
            st.session_state.photo_tab = 'camera'

    with t2:
        type_upload = "primary" if st.session_state.photo_tab == 'upload' else 'tertiary'
        if st.button('Upload photos', type=type_upload, width='stretch'):
            st.session_state.photo_tab = 'upload'

    if st.session_state.photo_tab == 'camera':
        cam_photo = st.camera_input('Take Snapshot', key='dialog_cam')
        if cam_photo:
            _append_photo_once(cam_photo.getvalue())

    if st.session_state.photo_tab == 'upload':
        uploaded_files = st.file_uploader('choose image files', type=['jpg', 'png', 'jpeg'], accept_multiple_files=True, key='dialog_upload')
        
        if uploaded_files:
            for f in uploaded_files:
                _append_photo_once(f.getvalue())

    st.divider()
    if st.button('Done', type='primary', width='stretch'):
        st.rerun()


def _append_photo_once(image_bytes):
    """Streamlit retains camera/uploader values across reruns; hash to avoid duplicates."""
    fingerprint = hashlib.sha256(image_bytes).hexdigest()
    seen = st.session_state.setdefault("attendance_photo_fingerprints", set())
    if fingerprint in seen:
        return
    try:
        image = ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes))).convert("RGB")
        image.load()
    except Exception:
        st.error("Could not read that image. Please choose a JPG or PNG photo.")
        return
    st.session_state.attendance_images.append(image)
    seen.add(fingerprint)
    st.toast("Photo added")
