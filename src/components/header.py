import streamlit as st


def header_home():
    st.markdown(
        """
        <div style="text-align:center; padding:1.3rem 0 .6rem;">
          <div style="font-size:2.6rem; line-height:1;">✦</div>
          <div style="font-size:1rem; font-weight:750; letter-spacing:.22em; color:#536dfe; margin-top:.6rem;">SNAPCLASS</div>
          <div style="font-size:.92rem; color:#68738d; margin-top:.45rem;">Smarter attendance, simpler classes.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def header_dashboard():
    st.markdown(
        """
        <div style="display:flex; align-items:center; gap:.65rem; padding:.3rem 0;">
          <div style="display:grid; place-items:center; width:2.7rem; height:2.7rem; border-radius:14px; background:#536dfe; color:white; font-size:1.25rem; font-weight:800;">S</div>
          <div style="font-size:1.05rem; font-weight:800; letter-spacing:.12em; color:#17213b;">SNAPCLASS</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
