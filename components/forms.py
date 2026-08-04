"""Reusable Streamlit form components without persistence logic."""

from collections.abc import Mapping
from datetime import date

import streamlit as st


def render_empresa_form(initial_values: Mapping[str, object] | None = None) -> tuple[bool, dict[str, object]]:
    """Render the company form and return its submitted values."""
    initial_values = initial_values or {}
    with st.form("empresa_form"):
        nombre = st.text_input("Nombre de la empresa *", value=str(initial_values.get("nombre") or ""))
        first_column, second_column = st.columns(2)
        with first_column:
            sector = st.text_input("Sector", value=str(initial_values.get("sector") or ""))
            ciudad = st.text_input("Ciudad", value=str(initial_values.get("ciudad") or ""))
        with second_column:
            numero_empleados = st.number_input(
                "Número de empleados",
                min_value=0,
                step=1,
                value=int(initial_values.get("numero_empleados") or 0),
            )
            responsable = st.text_input(
                "Responsable de la evaluación",
                value=str(initial_values.get("responsable") or ""),
            )
        fecha_registro = st.date_input(
            "Fecha de registro",
            value=initial_values.get("fecha_registro") or date.today(),
        )
        submitted = st.form_submit_button("Guardar empresa", type="primary")

    return submitted, {
        "nombre": nombre,
        "sector": sector,
        "ciudad": ciudad,
        "numero_empleados": int(numero_empleados),
        "responsable": responsable,
        "fecha_registro": fecha_registro,
    }


def render_evaluado_form() -> tuple[bool, dict[str, object]]:
    """Render the participant form and return its submitted values."""
    with st.form("evaluado_form", clear_on_submit=True):
        nombres = st.text_input("Nombres completos *")
        correo = st.text_input("Correo electrónico *", placeholder="nombre@empresa.com")
        first_column, second_column = st.columns(2)
        with first_column:
            cargo = st.text_input("Cargo")
        with second_column:
            departamento = st.text_input("Departamento")
        fecha = st.date_input("Fecha de evaluación", value=date.today())
        submitted = st.form_submit_button("Registrar evaluado", type="primary")

    return submitted, {
        "nombres": nombres,
        "correo": correo,
        "cargo": cargo,
        "departamento": departamento,
        "fecha": fecha,
    }
