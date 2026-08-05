"""Public home page for DataGob Score."""

from pathlib import Path

import streamlit as st

from utils.helpers import load_css


LOGO_PATH = Path("static/images/DataGob-Score-logo.jpeg")


def main() -> None:
    """Render the platform's main presentation page."""
    load_css()
    if LOGO_PATH.is_file():
        st.image(str(LOGO_PATH), width=220)
    st.title("DataGob Score")
    st.markdown(
        '<p class="page-intro">Plataforma de encuestas basada en Matriz de Madurez</p>',
        unsafe_allow_html=True,
    )
    st.subheader("Cómo usar la plataforma")
    first_column, second_column, third_column = st.columns(3)
    with first_column:
        _render_step("1", "Configure la empresa", "Registre la información básica de la PYME.")
    with second_column:
        _render_step("2", "Aplique la encuesta", "Cree un enlace y compártalo con el evaluado.")
    with third_column:
        _render_step("3", "Analice y exporte", "Consulte el dashboard y descargue los reportes.")
    st.info("Recomendación: seleccione en cada criterio el nivel más alto totalmente demostrado.")


def _render_step(number: str, title: str, description: str) -> None:
    """Render one concise workflow step."""
    st.markdown(
        f"""
        <section class="maturity-card workflow-step">
          <span class="step-number">{number}</span>
          <h3>{title}</h3>
          <p>{description}</p>
        </section>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
