"""Public one-time survey wizard accessed through an invitation token."""

import streamlit as st

from components.access import lock_public_survey
from components.cards import render_empty_state
from components.forms import render_evaluado_form
from components.progress import render_survey_progress
from config.database import get_db, init_db
from services.encuesta_service import (
    get_avance_encuesta,
    get_criterios_por_dominio,
    get_respuestas_por_criterio,
    list_dominios,
    save_respuesta,
)
from services.evaluacion_service import complete_evaluation, get_evaluation_by_token, start_evaluation
from services.resultado_service import calcular_y_guardar_resultados
from utils.constants import MATURITY_SCALE
from utils.helpers import load_css


def main() -> None:
    """Render an invitation-bound survey without exposing administration data."""
    init_db()
    load_css()
    st.title("Encuesta de madurez")

    token = st.query_params.get("token")
    if not token:
        render_empty_state("Use el enlace único enviado por el evaluador para responder la encuesta.")
        return
    lock_public_survey(token)

    with get_db() as session:
        evaluation = get_evaluation_by_token(session, token)
    if evaluation is None or evaluation.estado == "completada":
        st.error("Este enlace ya fue utilizado o no es válido.")
        return

    if evaluation.evaluado_id is None:
        st.caption("Registre sus datos para iniciar. Solo podrá completar esta encuesta una vez.")
        submitted, data = render_evaluado_form()
        if submitted:
            try:
                with get_db() as session:
                    start_evaluation(session, token, **data)
            except ValueError as error:
                st.error(str(error))
            else:
                st.rerun()
        return

    with get_db() as session:
        domains = list_dominios(session)
        progress = get_avance_encuesta(session, evaluation.evaluado_id)
    render_survey_progress(progress)

    state_key = f"survey_domain_index_{evaluation.id}"
    index = min(st.session_state.get(state_key, 0), len(domains) - 1)
    domain = domains[index]
    st.subheader(f"{index + 1}. {domain.nombre}")
    with get_db() as session:
        criteria = get_criterios_por_dominio(session, domain.id)
        answers = get_respuestas_por_criterio(session, evaluation.evaluado_id)

    for criterion in criteria:
        saved = answers.get(criterion.id)
        value = st.slider(
            f"{criterion.codigo} - {criterion.nombre}",
            0,
            5,
            value=saved.valor if saved else None,
            key=f"answer_{evaluation.id}_{criterion.id}",
            help=criterion.pregunta_diagnostica,
        )
        with st.expander("Ver guía por nivel"):
            descriptions = (
                criterion.nivel_0_desc,
                criterion.nivel_1_desc,
                criterion.nivel_2_desc,
                criterion.nivel_3_desc,
                criterion.nivel_4_desc,
                criterion.nivel_5_desc,
            )
            for level, description in enumerate(descriptions):
                st.write(f"**{level} - {MATURITY_SCALE[level]}:** {description}")
        if value is not None and (saved is None or value != saved.valor):
            with get_db() as session:
                save_respuesta(
                    session,
                    evaluado_id=evaluation.evaluado_id,
                    criterio_id=criterion.id,
                    valor=value,
                )
            st.rerun()

    previous_column, next_column = st.columns(2)
    with previous_column:
        if st.button("Dominio anterior", disabled=index == 0):
            st.session_state[state_key] = index - 1
            st.rerun()
    with next_column:
        if st.button("Siguiente dominio", disabled=index == len(domains) - 1):
            st.session_state[state_key] = index + 1
            st.rerun()

    if progress.answered_criteria == progress.total_criteria and st.button("Finalizar encuesta", type="primary"):
        with get_db() as session:
            calcular_y_guardar_resultados(session, evaluation.evaluado_id)
            complete_evaluation(session, evaluation.id)
        st.success("Encuesta completada correctamente. Gracias por su participación.")


if __name__ == "__main__":
    main()
