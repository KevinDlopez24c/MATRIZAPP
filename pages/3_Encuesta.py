"""Survey wizard with immediate answer persistence."""

import streamlit as st

from components.cards import render_empty_state, render_summary_card
from components.progress import render_survey_progress
from config.database import get_db, init_db
from services.encuesta_service import (
    get_avance_encuesta,
    get_criterios_por_dominio,
    get_respuestas_por_criterio,
    list_dominios,
    list_evaluados,
    save_respuesta,
)
from services.resultado_service import calcular_y_guardar_resultados
from utils.constants import MATURITY_SCALE
from utils.helpers import load_css


def main() -> None:
    """Render the participant survey, one domain at a time."""
    init_db()
    load_css()
    st.title("Encuesta de madurez")
    st.caption("Seleccione el nivel más alto totalmente demostrado para cada criterio.")

    with get_db() as session:
        evaluados = list_evaluados(session)
        domains = list_dominios(session)
    if not evaluados:
        render_empty_state("Registre un evaluado en “Nueva evaluación” antes de responder la encuesta.")
        return
    if not domains:
        render_empty_state("Aún no se ha importado la matriz de madurez.")
        return

    selected_evaluado = st.selectbox(
        "Evaluado",
        evaluados,
        format_func=lambda participant: f"{participant.nombres} · {participant.fecha:%d/%m/%Y}",
    )
    with get_db() as session:
        progress = get_avance_encuesta(session, selected_evaluado.id)
    render_survey_progress(progress)

    state_key = f"survey_domain_index_{selected_evaluado.id}"
    current_index = min(st.session_state.get(state_key, 0), len(domains) - 1)
    domain = domains[current_index]
    st.subheader(f"{current_index + 1}. {domain.nombre}")

    with get_db() as session:
        criteria = get_criterios_por_dominio(session, domain.id)
        answers = get_respuestas_por_criterio(session, selected_evaluado.id)

    for criterion in criteria:
        saved_answer = answers.get(criterion.id)
        current_value = saved_answer.valor if saved_answer else 0
        value = st.slider(
            f"{criterion.codigo} — {criterion.nombre}",
            min_value=0,
            max_value=5,
            value=current_value if saved_answer else None,
            key=f"answer_{selected_evaluado.id}_{criterion.id}",
            help=criterion.pregunta_diagnostica,
        )
        with st.expander("Ver guía por nivel"):
            st.write(f"**Pregunta diagnóstica:** {criterion.pregunta_diagnostica}")
            for level, description in enumerate(
                (
                    criterion.nivel_0_desc,
                    criterion.nivel_1_desc,
                    criterion.nivel_2_desc,
                    criterion.nivel_3_desc,
                    criterion.nivel_4_desc,
                    criterion.nivel_5_desc,
                )
            ):
                st.write(f"**{level} — {MATURITY_SCALE[level]}:** {description}")
        if value is not None and (saved_answer is None or value != saved_answer.valor):
            with get_db() as session:
                save_respuesta(
                    session,
                    evaluado_id=selected_evaluado.id,
                    criterio_id=criterion.id,
                    valor=value,
                )
            st.rerun()

    previous_column, next_column = st.columns(2)
    with previous_column:
        if st.button("← Dominio anterior", disabled=current_index == 0):
            st.session_state[state_key] = current_index - 1
            st.rerun()
    with next_column:
        if st.button("Siguiente dominio →", disabled=current_index == len(domains) - 1):
            st.session_state[state_key] = current_index + 1
            st.rerun()

    if progress.answered_criteria == progress.total_criteria:
        if st.button("Calcular y guardar resultados", type="primary"):
            with get_db() as session:
                result = calcular_y_guardar_resultados(session, selected_evaluado.id)
            render_summary_card(
                "Nivel global",
                f"{result.global_level} · {result.global_score:.2f}/5",
                result.global_interpretation,
            )
    else:
        st.warning("Complete todos los criterios para calcular los resultados ponderados.")


if __name__ == "__main__":
    main()
