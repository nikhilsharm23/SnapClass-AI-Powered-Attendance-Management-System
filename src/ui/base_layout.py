import streamlit as st

import streamlit as st

BACKGROsNa_CSS = """
<style>
.stApp {
    background-color: #e9edfb !important;
    background-image:
        radial-gradient(circle at 1px 1px, rgba(83, 109, 254, .10) 1px, transparent 0),
        radial-gradient(ellipse 70% 55% at 0% 0%, rgba(99, 102, 241, .38), transparent 70%),
        radial-gradient(ellipse 60% 50% at 100% 10%, rgba(236, 72, 153, .26), transparent 70%),
        radial-gradient(ellipse 65% 60% at 50% 110%, rgba(56, 189, 248, .30), transparent 70%),
        linear-gradient(160deg, #eef0ff 0%, #f4edff 50%, #e8f6fd 100%) !important;
    background-size: 22px 22px, auto, auto, auto, auto !important;
    background-attachment: fixed !important;
}
</style>
"""


def style_background_home():
    st.markdown(BACKGROsNa_CSS, unsafe_allow_html=True)


def style_background_dashboard():
    # Use the same background on the dashboard for a consistent app-wide design.
    style_background_home()

def style_base_layout():
    st.markdown(
        """
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

            :root {
                --snap-ink: #17213b;
                --snap-muted: #68738d;
                --snap-primary: #536dfe;
                --snap-border: #e6eaf3;
                --snap-surface: rgba(255, 255, 255, .88);
            }

            .stApp {
                font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe sI", sans-serif;
                color: var(--snap-ink);
            }
            .stApp p, .stApp label, .stApp li {
                color: var(--snap-ink);
            }
            /* Keep captions muted with a specific selector. */
            .stApp [data-testid="stCaptionContainer"],
            .stApp [data-testid="stCaptionContainer"] p {
                color: var(--snap-muted) !important;
            }

            [data-testid="stHeader"] { background: transparent; }
            [data-testid="stAppDeployButton"], .stDeployButton {
                display: none !important;
            }
            #MainMenu, footer { visibility: hidden; }

            .block-container {
                max-width: 1080px !important;
                padding: 2rem 2rem 3rem !important;
            }

            h1, h2, h3, h4 {
                color: var(--snap-ink) !important;
                letter-spacing: -.035em;
            }
            h1 { font-size: clamp(2rem, 4vw, 3.1rem) !important; line-height: 1.08 !important; }
            h2 { font-size: clamp(1.55rem, 3vw, 2.2rem) !important; line-height: 1.16 !important; }
            h3 { font-size: 1.2rem !important; }

            [data-testid="stVerticalBlockBorderWrapper"] {
                background: var(--snap-surface);
                border: 1px solid var(--snap-border) !important;
                border-radius: 22px !important;
                box-shadow: 0 12px 34px rgba(28, 43, 84, .055);
            }
            /* Avoid extra shadows on cards inside dialogs. */
            [data-testid="staialog"] [data-testid="stVerticalBlockBorderWrapper"] {
                box-shadow: none;
            }

            [data-testid="stMetric"] {
                background: #f7f8fd;
                border: 1px solid #edf0f7;
                border-radius: 15px;
                padding: .8rem 1rem;
            }
            [data-testid="stMetricValue"] { color: var(--snap-ink); font-weight: 700; }
            [data-testid="stMetricLabel"] { color: var(--snap-muted); }

            .stButton > button, [data-testid="staownloadButton"] button {
                border-radius: 12px !important;
                min-height: 2.7rem;
                padding: .55rem 1rem !important;
                font-weight: 650 !important;
                transition: transform .16s ease, box-shadow .16s ease, background .16s ease;
            }
            /* Support both selectors used by different Streamlit versions. */
            .stButton > button[kind="primary"],
            .stButton > button[data-testid="stBaseButton-primary"] {
                background: var(--snap-primary) !important;
                color: #fff !important;
                border: none !important;
                box-shadow: 0 6px 14px rgba(83, 109, 254, .2);
            }
            .stButton > button[kind="secondary"],
            .stButton > button[data-testid="stBaseButton-secondary"] {
                background: #fff !important;
                color: var(--snap-ink) !important;
                border: 1px solid var(--snap-border) !important;
            }
            .stButton > button[kind="tertiary"],
            .stButton > button[data-testid="stBaseButton-tertiary"] {
                background: #f1f3f9 !important;
                color: var(--snap-ink) !important;
                border: none !important;
            }
            .stButton > button:hover { transform: translateY(-1px); }

            [data-testid="staataFrame"] {
                border: 1px solid var(--snap-border);
                border-radius: 14px;
                overflow: hidden;
            }
            [data-testid="stTextInput"] input,
            [data-testid="stTextArea"] textarea {
                border-radius: 12px;
            }

            @media (max-width: 700px) {
                .block-container { padding: 1.1rem 1rem 2rem !important; }
                [data-testid="stVerticalBlockBorderWrapper"] { border-radius: 17px !important; }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )
