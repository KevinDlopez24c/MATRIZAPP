"""Administrator page for one-time survey invitations."""

import streamlit as st

from components.access import require_admin
from config.config import get_settings
from config.database import get_db, init_db
from services.evaluacion_service import create_invitation, list_evaluations, reset_evaluation
from utils.helpers import load_css


def _survey_url(token: str) -> str:
    """Build the public link using the deployment URL from configuration."""
    return f"{get_settings().public_base_url.rstrip('/')}/Encuesta?token={token}"


def main() -> None:
    """Create and reset one-time public survey links."""
    init_db()
    load_css()
    if not require_admin():
        st.stop()

    st.title("Gestionar evaluaciones")
    st.caption("Cree un enlace por persona. Cada enlace permite una sola encuesta finalizada.")

    if st.button("Generar enlace único de encuesta", type="primary"):
        with get_db() as session:
            invitation = create_invitation(session)
        st.success("Enlace creado. Compártalo con un único evaluado.")
        st.code(_survey_url(invitation.token_acceso))

    with get_db() as session:
        evaluations = list_evaluations(session)

    st.subheader("Enlaces de encuesta")
    if not evaluations:
        st.info("Aún no se han creado enlaces de encuesta.")
        return

    for evaluation in evaluations:
        participant = evaluation.evaluado
        label = participant.nombres if participant else "Pendiente de ser respondida"
        state = evaluation.estado.replace("_", " ").title()
        with st.expander(f"{label} · Estado: {state}"):
            st.code(_survey_url(evaluation.token_acceso))
            if participant:
                st.caption(
                    f"Cargo: {participant.cargo or 'No registrado'} · "
                    f"Departamento: {participant.departamento or 'No registrado'}"
                )
            st.caption(
                "Al reiniciar se eliminan los datos, respuestas y resultados actuales. "
                "El enlace anterior dejará de funcionar y se generará uno nuevo."
            )
            confirmed = st.checkbox(
                "Confirmo que deseo reiniciar esta encuesta.",
                key=f"confirm_reset_survey_{evaluation.id}",
            )
            if st.button(
                "Reiniciar y generar nuevo enlace",
                key=f"reset_survey_{evaluation.id}",
                disabled=not confirmed,
            ):
                with get_db() as session:
                    reset_evaluation(session, evaluation.id)
                st.success("Encuesta reiniciada. Actualice esta página para ver y copiar el nuevo enlace.")
                st.rerun()


if __name__ == "__main__":
    main()
