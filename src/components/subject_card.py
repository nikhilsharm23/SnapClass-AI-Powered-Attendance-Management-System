import streamlit as st


def subject_card(
    name,
    code,
    section,
    stats,
    footer_callback=None,
    render_footer=None,
):
    with st.container(border=True):
        st.subheader(name)
        st.caption(f"{code}  ·  Section {section}")

        if stats:
            cols = st.columns(len(stats))
            for col, (icon, label, value) in zip(cols, stats):
                with col:
                    st.metric(label=f"{icon} {label}", value=value)

        callback = footer_callback or render_footer
        if callback:
            callback()
