import io
from urllib.parse import urlencode, urlsplit

import segno
import streamlit as st

from src.Database.db import normalize_code
from src.pipelines.photo_hub import create_session, is_valid


# =========================================================
# HELPERS
# =========================================================

def _clean_base(url: str) -> str:
    url = url.strip().rstrip("/")
    if not url.startswith(("https://", "http://")):
        url = f"https://{url}"
    return url


def _secret_base(key: str):
    """Secrets se base URL lo. Nahi mila to None."""
    value = st.secrets.get(key)
    if not isinstance(value, str) or not value.strip():
        return None
    return _clean_base(value)


def _current_app_base():
    """Infer the app origin from the active browser request when possible."""
    try:
        parsed = urlsplit(st.context.url)
        if parsed.scheme and parsed.netloc:
            return f"{parsed.scheme}://{parsed.netloc}"

        headers = st.context.headers
        host = headers.get("x-forwarded-host") or headers.get("host")
        if host:
            protocol = (headers.get("x-forwarded-proto") or "http").split(",", 1)[0].strip()
            return _clean_base(f"{protocol}://{host.split(',', 1)[0].strip()}")
    except Exception:
        return None
    return None


@st.cache_data
def make_qr_png(url: str) -> bytes:
    out = io.BytesIO()
    segno.make(url).save(out, kind="png", scale=10, border=1)
    return out.getvalue()


def _start_photo_session(subject_id):
    st.session_state[f"photo_token_{subject_id}"] = create_session(subject_id)


# =========================================================
# TAB 1: JOIN LINK (students ke liye)
# =========================================================

def _join_tab(subject_name, join_code):
    app_url = _secret_base("APP_URL") or _current_app_base()

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Subject code**")
        st.code(join_code, language="text")
        if app_url:
            join_url = f"{app_url}/?{urlencode({'join-code': join_code})}"
            st.markdown("**Enrollment link**")
            st.code(join_url, language="text")
            st.link_button("Open enrollment link", join_url, width="stretch")
            st.caption("Public app par students is link se enroll kar sakte hain.")
        else:
            st.info("Link URL unavailable. Students can still join with the subject code above.")

    with col2:
        if app_url:
            st.markdown("**Scan to join**")
            st.image(make_qr_png(join_url), caption=f"{subject_name} enrollment")
        else:
            st.markdown("**Share the code**")
            st.code(join_code, language="text")


# =========================================================
# TAB 2: PHONE PHOTO UPLOAD (laptop ke local IP par)
# =========================================================

def _upload_tab(subject_id):
    local_base = _secret_base("LOCAL_BASE_URL") or _current_app_base()
    if not local_base:
        st.error(
            "Phone upload link could not be determined. Set LOCAL_BASE_URL in "
            ".streamlit/secrets.toml to your laptop's network URL, for example "
            "http://192.168.1.5:8501."
        )
        return

    if "localhost" in local_base or "127.0.0.1" in local_base:
        st.info(
            "For phone uploads, set LOCAL_BASE_URL to your laptop's Wi-Fi IP "
            "(for example http://192.168.1.5:8501); localhost only works on this computer."
        )

    token_key = f"photo_token_{subject_id}"

    if token_key not in st.session_state or not is_valid(st.session_state[token_key]):
        st.write("Phone se class photo bhejne ke liye session shuru karo.")
        st.button(
            "Start photo session",
            type="primary",
            width="stretch",
            key=f"start_photo_{subject_id}",
            on_click=_start_photo_session,
            args=(subject_id,),
        )
        return

    token = st.session_state[token_key]
    upload_url = f"{local_base}/?{urlencode({'upload': token})}"

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Phone par ye link ya QR kholo**")
        st.code(upload_url, language="text")
        st.caption(
            "Phone aur laptop same WiFi par hone chahiye. "
            "Laptop par app --server.address 0.0.0.0 ke saath chalna chahiye."
        )
        st.button(
            "Naya session banao",
            width="stretch",
            key=f"new_photo_{subject_id}",
            on_click=_start_photo_session,
            args=(subject_id,),
        )

    with col2:
        st.markdown("**Scan to upload**")
        st.image(make_qr_png(upload_url), caption="Class photo upload")


# =========================================================
# DIALOG
# =========================================================

@st.dialog("Share Class Link", width="large")
def share_subject_dialog(subject_name, subject_code, subject_id=None):
    join_code = normalize_code(subject_code)

    st.header(f"{subject_name}")
    st.caption(f"Subject code: {join_code}")

    if subject_id is None:
        _join_tab(subject_name, join_code)
        return

    tab_join, tab_upload = st.tabs(["Join students", "Phone se photo"])
    with tab_join:
        _join_tab(subject_name, join_code)
    with tab_upload:
        _upload_tab(subject_id)
