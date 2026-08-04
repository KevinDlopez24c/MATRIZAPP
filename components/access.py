"""Presentation guards for administrative and public survey areas."""

import streamlit as st

from services.acceso_service import validate_admin_code


def lock_public_survey(token: str) -> None:
    """Keep a token-based respondent inside the isolated public survey flow."""
    st.session_state["public_survey_token"] = token
    st.markdown(
        """
        <style>
        [data-testid="stSidebar"], [data-testid="stSidebarNav"],
        [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] {
            display: none !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def require_admin() -> bool:
    """Allow administrative pages only after evaluator code validation."""
    if st.session_state.get("admin_authorized"):
        return True
    if st.session_state.get("public_survey_token"):
        st.error("Esta sesión está reservada para responder la encuesta mediante su enlace único.")
        st.info("Para acceder a la administración, abra una nueva ventana del navegador.")
        return False

    st.warning("Esta sección es exclusiva para el evaluador.")
    code = st.text_input("Código administrativo", type="password")
    if st.button("Acceder", type="primary"):
        if validate_admin_code(code):
            st.session_state["admin_authorized"] = True
            st.rerun()
        st.error("Código administrativo inválido.")
    return False
