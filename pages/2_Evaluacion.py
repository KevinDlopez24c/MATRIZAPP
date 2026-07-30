"""Participant registration page for a new assessment."""

import streamlit as st

from components.cards import render_empty_state, render_summary_card
from components.forms import render_evaluado_form
from config.database import get_db, init_db
from services.encuesta_service import create_evaluado, eliminar_encuesta, list_evaluados
from utils.helpers import load_css


def main() -> None:
    """Render participant registration and the current participant list."""
    init_db()
    load_css()
    st.title("Nueva evaluación")
    st.caption("Registre a la persona que responderá la encuesta de madurez.")

    submitted, form_data = render_evaluado_form()
    if submitted:
        try:
            with get_db() as session:
                create_evaluado(session, **form_data)
        except ValueError as error:
            st.error(str(error))
        else:
            st.success("Evaluado registrado correctamente.")
            st.rerun()

    with get_db() as session:
        evaluados = list_evaluados(session)

    st.subheader("Evaluados registrados")
    if not evaluados:
        render_empty_state("Aún no hay evaluados registrados.")
        return

    for evaluado in evaluados:
        render_summary_card(
            evaluado.nombres,
            evaluado.cargo or "Sin cargo registrado",
            f"{evaluado.departamento or 'Sin departamento'} · {evaluado.fecha:%d/%m/%Y}",
        )
        with st.expander(f"Gestionar encuesta de {evaluado.nombres}"):
            st.caption(
                "Esta acción elimina las respuestas y resultados de la encuesta, "
                "pero conserva los datos del evaluado para que pueda responderla otra vez."
            )
            confirmation = st.checkbox(
                "Confirmo que deseo eliminar esta encuesta.",
                key=f"confirm_delete_survey_{evaluado.id}",
            )
            if st.button(
                "Eliminar encuesta y reiniciar",
                key=f"delete_survey_{evaluado.id}",
                disabled=not confirmation,
            ):
                with get_db() as session:
                    deletion = eliminar_encuesta(session, evaluado.id)
                st.success(
                    "Encuesta eliminada: "
                    f"{deletion.answers_deleted} respuestas y {deletion.results_deleted} resultados removidos."
                )
                st.rerun()


if __name__ == "__main__":
    main()
