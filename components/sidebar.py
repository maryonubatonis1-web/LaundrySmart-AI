import streamlit as st

from core.auth import logout


def render_sidebar(username: str) -> None:
    with st.sidebar:
        st.markdown('<div class="sidebar-brand">LaundrySmart AI</div>', unsafe_allow_html=True)
        st.caption("Sistem pengelolaan transaksi laundry")
        st.divider()
        st.caption(f"Administrator · {username}")
        if st.button("Logout", use_container_width=True, key="sidebar_logout"):
            logout()
            st.rerun()
