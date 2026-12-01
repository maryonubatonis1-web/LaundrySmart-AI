from pathlib import Path

import streamlit as st


PAGES = [
    "Dashboard",
    "Pelanggan",
    "Transaksi",
    "Pembayaran",
    "Status Pesanan",
    "AI Assistant",
    "Riwayat Transaksi",
    "Laporan PDF",
]


def topbar_navigation() -> str:
    nav_column, theme_column, logo_column = st.columns(
        [8.1, 1.05, 2.85],
        vertical_alignment="center",
    )
    with nav_column:
        page = st.radio(
            "Halaman",
            PAGES,
            horizontal=True,
            label_visibility="collapsed",
            key="top_navigation",
        )

    with theme_column:
        st.selectbox(
            "Tema",
            ["Terang", "Gelap"],
            label_visibility="collapsed",
            key="app_theme",
        )

    with logo_column:
        logo_path = Path(__file__).resolve().parent.parent / "assets" / "logo.png"
        logo, brand = st.columns([1.25, 1.9], vertical_alignment="center")
        if logo_path.exists():
            with logo:
                st.image(str(logo_path), width=128)
            with brand:
                st.markdown(
                    """
                    <div style="
                        color: var(--text);
                        font-size: 1.55rem;
                        font-weight: 800;
                        line-height: 1.15;
                        letter-spacing: -0.02em;
                    ">LaundrySmart AI</div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            with logo:
                st.markdown(
                    """
                    <div style="
                        width: 118px;
                        height: 118px;
                        border: 1.5px dashed #94a3b8;
                        border-radius: 18px;
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        background: var(--surface);
                        color: var(--muted);
                        font-size: 0.8rem;
                        font-weight: 700;
                        text-align: center;
                    ">LOGO</div>
                    """,
                    unsafe_allow_html=True,
                )
            with brand:
                st.markdown(
                    """
                    <div style="
                        color: var(--text);
                        font-size: 1.55rem;
                        font-weight: 800;
                        line-height: 1.15;
                        letter-spacing: -0.02em;
                    ">LaundrySmart AI</div>
                    """,
                    unsafe_allow_html=True,
                )
    st.divider()
    return page
