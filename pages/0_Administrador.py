"""Entry page for the evaluator's administration session."""

import streamlit as st

from components.access import require_admin
from utils.helpers import load_css

load_css()
st.title("Acceso del evaluador")
st.caption("Ingrese el código administrativo para gestionar encuestas y consultar resultados.")
if require_admin():
    st.success("Acceso administrativo habilitado para esta sesión.")
