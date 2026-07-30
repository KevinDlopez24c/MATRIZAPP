"""Presentation helpers with no business logic."""

from pathlib import Path

import streamlit as st


def load_css(css_path: str = "static/css/main.css") -> None:
    """Inject the project's CSS stylesheet into the Streamlit page."""
    stylesheet = Path(css_path)
    if stylesheet.exists():
        st.markdown(f"<style>{stylesheet.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def format_score(score: float) -> str:
    """Format a maturity score for user-facing display."""
    return f"{score:.2f} / 5.00"
