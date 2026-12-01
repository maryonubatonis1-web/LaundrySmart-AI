import streamlit as st


def metric_card(label: str, value: str, help_text: str | None = None) -> None:
    st.metric(label, value)
    if help_text:
        st.caption(help_text)
