import streamlit as st


def metric_card(label: str, value: str, delta: str | None = None) -> None:
    st.metric(label, value, delta)
