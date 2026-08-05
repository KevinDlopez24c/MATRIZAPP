"""Streamlit application entry point and navigation registry."""

from pathlib import Path

import streamlit as st

from config.config import get_settings
from config.database import init_db

LOGO_PATH = Path("static/images/DataGob-Score-logo.jpeg")


def main() -> None:
    """Configure the application and render its explicit navigation."""
    settings = get_settings()
    st.set_page_config(page_title=settings.app_name, page_icon="📊", layout="wide")
    init_db()

    if LOGO_PATH.is_file():
        st.logo(str(LOGO_PATH), size="large")

    pages = {
        "DataGob Score": [
            st.Page("views/home.py", title="Home", icon=":material/home:", default=True),
            st.Page("pages/1_Empresa.py", title="Empresa", icon=":material/domain:"),
            st.Page("pages/2_Evaluacion.py", title="Evaluación", icon=":material/person_add:"),
            st.Page("pages/3_Encuesta.py", title="Encuesta", icon=":material/checklist:"),
            st.Page("pages/4_Resultados.py", title="Resultados", icon=":material/analytics:"),
            st.Page("pages/5_Reportes.py", title="Reportes", icon=":material/description:"),
            st.Page("pages/6_Dashboard_General.py", title="Dashboard general", icon=":material/dashboard:"),
        ],
        "Administración": [
            st.Page("pages/0_Administrador.py", title="Administrador", icon=":material/admin_panel_settings:"),
        ],
    }
    selected_page = st.navigation(pages, position="sidebar")
    selected_page.run()


if __name__ == "__main__":
    main()
