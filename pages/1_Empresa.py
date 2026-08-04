"""Company setup page."""

import streamlit as st

from components.cards import render_summary_card
from components.access import require_admin
from components.forms import render_empresa_form
from config.database import get_db, init_db
from services.empresa_service import create_empresa, get_empresa, update_empresa
from utils.helpers import load_css


def main() -> None:
    """Render the singleton company configuration workflow."""
    init_db()
    load_css()
    if not require_admin():
        st.stop()
    st.title("Empresa")
    st.caption("Configure los datos de la PYME que será evaluada.")

    with get_db() as session:
        empresa = get_empresa(session)
        initial_values = (
            {
                "nombre": empresa.nombre,
                "sector": empresa.sector,
                "ciudad": empresa.ciudad,
                "numero_empleados": empresa.numero_empleados,
                "responsable": empresa.responsable,
                "fecha_registro": empresa.fecha_registro,
            }
            if empresa
            else None
        )

    if empresa:
        render_summary_card(
            "Empresa configurada",
            empresa.nombre,
            "Puede actualizar los datos cuando sea necesario.",
        )
    else:
        st.info("Registre la empresa antes de iniciar una evaluación.")

    submitted, form_data = render_empresa_form(initial_values)
    if not submitted:
        return

    try:
        with get_db() as session:
            if get_empresa(session) is None:
                create_empresa(session, **form_data)
                message = "Empresa registrada correctamente."
            else:
                update_empresa(session, **form_data)
                message = "Datos de la empresa actualizados correctamente."
    except ValueError as error:
        st.error(str(error))
        return

    st.success(message)
    st.rerun()


if __name__ == "__main__":
    main()
