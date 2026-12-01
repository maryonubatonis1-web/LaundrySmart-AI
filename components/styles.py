from pathlib import Path

import streamlit as st


def load_styles() -> None:
    css_path = Path(__file__).resolve().parent.parent / "assets" / "style.css"
    if not css_path.is_file():
        raise FileNotFoundError(f"File stylesheet tidak ditemukan: {css_path}")
    css = css_path.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
