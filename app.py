"""Streamlit application entry point and navigation registry."""

import streamlit as st

from config.config import get_settings
from config.database import init_db


def main() -> None:
    """Configure the application and render its explicit navigation."""
    settings = get_settings()
    st.set_page_config(page_title=settings.app_name, page_icon="📊", layout="wide")
    init_db()

    pages = {
        "DataGob Score": [
            st.Page("views/home.py", title="HOME", default=True),
            st.Page("pages/1_Empresa.py", title="Empresa"),
            st.Page("pages/2_Evaluacion.py", title="Evaluación"),
            st.Page("pages/3_Encuesta.py", title="Encuesta"),
            st.Page("pages/4_Resultados.py", title="Resultados"),
            st.Page("pages/5_Reportes.py", title="Reportes"),
            st.Page("pages/6_Dashboard_General.py", title="Dashboard general"),
        ],
        "Administración": [
            st.Page("pages/0_Administrador.py", title="Administrador"),
        ],
    }
    selected_page = st.navigation(pages, position="sidebar")
    selected_page.run()


if __name__ == "__main__":
    main()
