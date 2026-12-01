import streamlit as st
from dotenv import load_dotenv

from components.sidebar import render_sidebar
from components.styles import load_styles
from core.auth import credentials_configured, login
from pages.ai_analyst import render as render_ai_analyst
from pages.algorithm_lab import render as render_algorithm_lab
from pages.dashboard import render as render_dashboard
from pages.laporan import render as render_reports
from pages.pembayaran import render as render_payments
from pages.pendaftaran import render as render_registration
from pages.transaksi import render as render_transactions


load_dotenv(override=True)
st.set_page_config(
    page_title="LaundrySmart AI",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _render_login() -> bool:
    if st.session_state.get("logged_in"):
        return True

    st.title("LaundrySmart AI")
    st.caption("Masuk sebagai administrator untuk mengelola operasional laundry.")
    with st.form("login_form"):
        username = st.text_input("Username atau email", key="login_username")
        password = st.text_input(
            "Password",
            type="password",
            key="login_password",
        )
        submitted = st.form_submit_button("Login", use_container_width=True)

    if submitted:
        if not username.strip() or not password:
            st.error("Username dan password wajib diisi.")
        elif not credentials_configured():
            st.error(
                "Akun administrator belum dikonfigurasi. Isi ADMIN_USERNAME dan "
                "ADMIN_PASSWORD_HASH pada environment atau Streamlit Secrets."
            )
        elif login(username, password):
            st.session_state.pop("login_password", None)
            st.rerun()
        else:
            st.error("Username atau password salah.")
    return False


page_renderers = {
    "Overview Dashboard": render_dashboard,
    "Pendaftaran Laundry": render_registration,
    "Manajemen Pembayaran": render_payments,
    "Manajemen Transaksi": render_transactions,
    "Algorithm Lab": render_algorithm_lab,
    "AI Analyst": render_ai_analyst,
    "Laporan Usaha": render_reports,
}
navigation_pages = {
    name: st.Page(
        renderer,
        title=name,
        url_path=name.lower().replace(" ", "-"),
        default=name == "Overview Dashboard",
    )
    for name, renderer in page_renderers.items()
}
active_page = st.navigation(
    list(navigation_pages.values()),
    position="sidebar" if st.session_state.get("logged_in") else "hidden",
)

load_styles()
if not _render_login():
    st.stop()

render_sidebar(st.session_state.get("username", "Administrator"))
pending_page = st.session_state.pop("pending_navigation", None)
if pending_page in navigation_pages and active_page.title != pending_page:
    target_page = navigation_pages[pending_page]
    st.switch_page(target_page)
active_page.run()
