import streamlit as st

from src.components.footer import footer_home
from src.components.header import header_home
from src.ui.base_layout import style_background_home, style_base_layout

HOME_CSS = """
<style>
@keyframes fadeUp {
    from { opacity: 0; transform: translateY(12px); }
    to   { opacity: 1; transform: translateY(0); }
}
@keyframes pulseDot {
    0%, 100% { box-shadow: 0 0 0 0 rgba(34,197,94,.55); }
    70%      { box-shadow: 0 0 0 8px rgba(34,197,94,0); }
}

/* ---------- HERO ---------- */
.hero {
    display: grid;
    grid-template-columns: 1.1fr 0.9fr;
    gap: 2rem;
    align-items: center;
    background: linear-gradient(135deg, #3b4fe0 0%, #6d5dfc 50%, #a21caf 100%);
    border-radius: 28px;
    padding: 2.6rem 2.2rem;
    color: #fff;
    box-shadow: 0 24px 50px rgba(79,70,229,.28);
    margin-bottom: 1.8rem;
    animation: fadeUp .5s ease both;
}
.hero-eyebrow {
    display: inline-block;
    font-size: .7rem;
    font-weight: 800;
    letter-spacing: .14em;
    text-transform: uppercase;
    background: rgba(255,255,255,.16);
    border: 1px solid rgba(255,255,255,.3);
    border-radius: 999px;
    padding: .3rem .8rem;
    margin-bottom: 1rem;
}
.hero-title {
    font-size: clamp(1.8rem, 3.6vw, 2.5rem);
    font-weight: 800;
    letter-spacing: -.035em;
    line-height: 1.12;
    margin: 0 0 .8rem 0;
}
.hero-sub {
    font-size: 1rem;
    line-height: 1.6;
    opacity: .92;
    margin: 0;
}

/* Preview card (mock UI) */
.preview {
    background: rgba(255,255,255,.96);
    color: #17213b;
    border-radius: 20px;
    padding: 1.1rem 1.1rem 1rem 1.1rem;
    box-shadow: 0 18px 36px rgba(15,23,42,.25);
}
.preview-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: .8rem;
}
.preview-title { font-weight: 700; font-size: .95rem; }
.live {
    display: inline-flex;
    align-items: center;
    gap: .35rem;
    font-size: .72rem;
    font-weight: 700;
    color: #15803d;
}
.live::before {
    content: "";
    width: 8px; height: 8px;
    border-radius: 50%;
    background: #22c55e;
    animation: pulseDot 1.8s infinite;
}
.preview-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: .55rem .2rem;
    border-top: 1px solid #eef1f7;
    font-size: .88rem;
}
.preview-name { display: flex; align-items: center; gap: .55rem; font-weight: 600; }
.avatar {
    width: 28px; height: 28px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: .72rem; font-weight: 800; color: #fff;
}
.tag-ok  { background: #dcfce7; color: #15803d; padding: .18rem .55rem; border-radius: 999px; font-size: .72rem; font-weight: 700; }
.tag-no  { background: #fee2e2; color: #b91c1c; padding: .18rem .55rem; border-radius: 999px; font-size: .72rem; font-weight: 700; }

/* ---------- ROLE CARDS ---------- */
.role-head {
    display: flex;
    align-items: center;
    gap: 14px;
    margin-bottom: .9rem;
}
.role-icon {
    width: 52px; height: 52px;
    border-radius: 16px;
    display: flex; align-items: center; justify-content: center;
    font-size: 26px;
    flex-shrink: 0;
}
.icon-student { background: linear-gradient(135deg,#eef0ff,#e0e7ff); }
.icon-teacher { background: linear-gradient(135deg,#fdf2f8,#ffedd5); }
.role-tag {
    font-size: .68rem;
    font-weight: 800;
    letter-spacing: .12em;
    text-transform: uppercase;
}
.tag-student { color: #4f63f5; }
.tag-teacher { color: #db2777; }
.role-title {
    font-size: 1.25rem;
    font-weight: 750;
    color: #17213b;
    letter-spacing: -.02em;
}
.role-desc {
    color: #68738d;
    font-size: .92rem;
    line-height: 1.5;
    margin: 0 0 .9rem 0;
}
.role-points { list-style: none; padding: 0; margin: 0 0 1rem 0; }
.role-points li {
    color: #17213b;
    font-size: .9rem;
    padding: .3rem 0;
    display: flex;
    gap: .55rem;
    align-items: center;
}
.role-points li::before {
    content: "";
    width: 6px; height: 6px;
    border-radius: 50%;
    background: #4f63f5;
    flex-shrink: 0;
}
.icon-teacher + * ~ .role-points li::before { background: #db2777; }

/* Hover lift, sirf role cards ke container par */
[data-testid="stVerticalBlockBorderWrapper"]:has(.role-card) {
    transition: transform .22s ease, box-shadow .22s ease;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.role-card):hover {
    transform: translateY(-3px);
    box-shadow: 0 20px 40px rgba(79,70,229,.14) !important;
}

/* ---------- SECTIONS ---------- */
.section-title {
    text-align: center;
    font-size: 1.4rem;
    font-weight: 800;
    letter-spacing: -.02em;
    color: #17213b;
    margin: 2.6rem 0 .2rem 0;
}
.section-sub {
    text-align: center;
    color: #68738d;
    font-size: .94rem;
    margin: 0 0 1.3rem 0;
}

/* ---------- TIMELINE ---------- */
.timeline {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 1rem;
    position: relative;
}
.timeline::before {
    content: "";
    position: absolute;
    top: 22px; left: 16%; right: 16%;
    height: 2px;
    background: linear-gradient(90deg,#818cf8,#f472b6);
    opacity: .5;
}
.tl-step {
    position: relative;
    text-align: center;
    padding: 0 .5rem;
}
.tl-dot {
    width: 44px; height: 44px;
    margin: 0 auto .8rem auto;
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    background: #fff;
    border: 2px solid #818cf8;
    color: #4f63f5;
    font-weight: 800;
    box-shadow: 0 6px 14px rgba(79,99,245,.18);
    position: relative;
    z-index: 1;
}
.tl-title { font-weight: 700; color: #17213b; font-size: .95rem; margin-bottom: .2rem; }
.tl-text  { color: #68738d; font-size: .85rem; line-height: 1.45; }

/* ---------- CTA STRIP ---------- */
.cta {
    margin-top: 2.4rem;
    border-radius: 22px;
    padding: 1.4rem 1.6rem;
    background: #17213b;
    color: #fff;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    flex-wrap: wrap;
}
.cta-title { font-weight: 800; font-size: 1.1rem; }
.cta-text  { opacity: .75; font-size: .9rem; }

/* ---------- RESPONSIVE ---------- */
@media (max-width: 800px) {
    .hero { grid-template-columns: 1fr; padding: 1.8rem 1.4rem; }
    .timeline { grid-template-columns: 1fr; }
    .timeline::before { display: none; }
}
@media (prefers-reduced-motion: reduce) {
    .hero, [data-testid="stVerticalBlockBorderWrapper"]:has(.role-card) { animation: none !important; }
    .live::before { animation: none; }
}
</style>
"""

ROLE_CARDS = [
    {
        "icon": "🎓",
        "icon_class": "icon-student",
        "tag": "Student",
        "tag_class": "tag-student",
        "title": "Student Portal",
        "desc": "View your attendance and join subjects in seconds.",
        "points": ["Log in with your face", "Join with a code or QR", "Track attendance per subject"],
        "button": "Continue as Student",
        "role": "student",
        "key": "home_student_portal",
    },
    {
        "icon": "👩‍🏫",
        "icon_class": "icon-teacher",
        "tag": "Teacher",
        "tag_class": "tag-teacher",
        "title": "Teacher Portal",
        "desc": "Manage subjects and take attendance with AI.",
        "points": ["Attendance from a classroom photo", "Attendance from voice", "Records and reports"],
        "button": "Continue as Teacher",
        "role": "teacher",
        "key": "home_teacher_portal",
    },
]

TIMELINE = [
    ("1", "Register or log in", "Set up your profile with your face and, optionally, your voice."),
    ("2", "Join a subject", "Enter the code or scan the QR shared by your teacher."),
    ("3", "Take attendance", "Teachers scan a classroom photo or a voice recording. Done."),
]

PREVIEW_ROWS = [
    ("A", "#6366f1", "Aarav Sharma", True),
    ("N", "#ec4899", "Neha Verma", True),
    ("R", "#0ea5e9", "Rohan Gupta", False),
]


def _hero():
    rows = "".join(
        f'<div class="preview-row">'
        f'<div class="preview-name"><span class="avatar" style="background:{color}">{initial}</span>{name}</div>'
        f'<span class="{"tag-ok" if ok else "tag-no"}">{"Present" if ok else "Absent"}</span>'
        f"</div>"
        for initial, color, name, ok in PREVIEW_ROWS
    )
    st.markdown(
        '<div class="hero">'
        '<div>'
        '<div class="hero-eyebrow">Smart Attendance System</div>'
        '<div class="hero-title">Attendance, reimagined with AI</div>'
        '<p class="hero-sub">Take attendance from a classroom photo or a voice recording. '
        'No roll calls, no paperwork.</p>'
        "</div>"
        '<div class="preview">'
        '<div class="preview-head"><div class="preview-title">Live preview</div>'
        '<span class="live">Session active</span></div>'
        f"{rows}"
        "</div>"
        "</div>",
        unsafe_allow_html=True,
    )


def _role_card(card):
    points = "".join(f"<li>{p}</li>" for p in card["points"])
    st.markdown(
        '<div class="role-card"></div>'
        '<div class="role-head">'
        f'<div class="role-icon {card["icon_class"]}">{card["icon"]}</div>'
        "<div>"
        f'<div class="role-tag {card["tag_class"]}">{card["tag"]}</div>'
        f'<div class="role-title">{card["title"]}</div>'
        "</div></div>"
        f'<div class="role-desc">{card["desc"]}</div>'
        f'<ul class="role-points">{points}</ul>',
        unsafe_allow_html=True,
    )
    if st.button(
        card["button"],
        type="primary",
        width="stretch",
        icon=":material/arrow_forward:",
        icon_position="right",
        key=card["key"],
    ):
        st.session_state["login_type"] = card["role"]
        st.rerun()


def _timeline():
    st.markdown('<div class="section-title">How it works</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-sub">Three steps from sign-up to a saved register.</div>',
        unsafe_allow_html=True,
    )
    steps = "".join(
        f'<div class="tl-step"><div class="tl-dot">{n}</div>'
        f'<div class="tl-title">{title}</div>'
        f'<div class="tl-text">{text}</div></div>'
        for n, title, text in TIMELINE
    )
    st.markdown(f'<div class="timeline">{steps}</div>', unsafe_allow_html=True)


def _cta_strip():
    st.markdown(
        '<div class="cta">'
        '<div><div class="cta-title">Ready to save time in every class?</div>'
        '<div class="cta-text">Pick your portal above to get started.</div></div>'
        "</div>",
        unsafe_allow_html=True,
    )


def home_screen():
    style_background_home()
    style_base_layout()
    st.markdown(HOME_CSS, unsafe_allow_html=True)

    header_home()
    _hero()

    left, right = st.columns(2, gap="medium")
    with left:
        with st.container(border=True):
            _role_card(ROLE_CARDS[0])
    with right:
        with st.container(border=True):
            _role_card(ROLE_CARDS[1])

    _timeline()
    _cta_strip()
    footer_home()
