"""Reusable Streamlit cards for summary information."""

import streamlit as st


def render_summary_card(title: str, value: str, description: str) -> None:
    """Render a compact, accessible card with a primary value."""
    st.markdown(
        f"""
        <section class="maturity-card">
          <p class="card-label">{title}</p>
          <h3>{value}</h3>
          <p>{description}</p>
        </section>
        """,
        unsafe_allow_html=True,
    )


def render_empty_state(message: str) -> None:
    """Render a neutral empty-state message."""
    st.info(message)


def render_kpi(label: str, value: str, help_text: str | None = None) -> None:
    """Render a native Streamlit KPI card."""
    st.metric(label=label, value=value, help=help_text)
