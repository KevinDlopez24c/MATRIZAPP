"""Reusable completion indicator for the survey wizard."""

import streamlit as st

from services.encuesta_service import SurveyProgress


def render_survey_progress(progress: SurveyProgress) -> None:
    """Render answer count and percentage completion."""
    st.progress(progress.percentage / 100)
    st.caption(
        f"Progreso: {progress.answered_criteria} de {progress.total_criteria} criterios "
        f"({progress.percentage:.0f} %)."
    )
