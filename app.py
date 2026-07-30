"""Streamlit entry point for the data maturity assessment platform."""

import streamlit as st

from config.config import get_settings
from config.database import init_db
from utils.helpers import load_css


def main() -> None:
    """Configure and render the initial application shell."""
    settings = get_settings()
    st.set_page_config(page_title=settings.app_name, page_icon="📊", layout="wide")
    init_db()
    load_css()

    with st.sidebar:
        st.title("MatrizApp")
        st.caption("Evaluación de madurez en gestión de datos")
        st.divider()
        st.info("La navegación funcional se incorporará en las siguientes etapas.")

    st.title("Matriz de Madurez en Gestión de Datos")
    st.markdown(
        """
        <p class="page-intro">
          Evalúe el nivel de madurez en gestión de datos de una PYME con una matriz
          ponderada basada en evidencia.
        </p>
        """,
        unsafe_allow_html=True,
    )
    st.subheader("Cómo usar la plataforma")
    first_column, second_column, third_column = st.columns(3)
    with first_column:
        _render_step("1", "Configure la empresa", "Registre la información básica de la PYME.")
    with second_column:
        _render_step("2", "Aplique la encuesta", "Cree un evaluado y responda los 37 criterios.")
    with third_column:
        _render_step("3", "Analice y exporte", "Consulte el dashboard y descargue los reportes.")
    st.info("Recomendación: seleccione en cada criterio el nivel más alto totalmente demostrado.")


def _render_step(number: str, title: str, description: str) -> None:
    """Render one concise home-page usage step."""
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
