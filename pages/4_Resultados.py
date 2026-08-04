"""Maturity-results dashboard page."""

import pandas as pd
import streamlit as st

from components.cards import render_empty_state, render_kpi
from components.access import require_admin
from components.charts import create_domain_bar_chart, create_maturity_radar
from config.database import get_db, init_db
from services.dashboard_service import get_dashboard_data
from services.evaluacion_service import list_completed_evaluados
from utils.helpers import load_css


def main() -> None:
    """Render KPIs, charts, strengths, opportunities and recommendations."""
    init_db()
    load_css()
    if not require_admin():
        st.stop()
    st.title("Resultados de madurez")
    st.caption("Análisis ponderado basado en los criterios importados desde la matriz Excel.")

    with get_db() as session:
        evaluados = list_completed_evaluados(session)
    if not evaluados:
        render_empty_state("Registre un evaluado y complete su encuesta para ver resultados.")
        return

    selected_evaluado = st.selectbox(
        "Evaluado",
        evaluados,
        format_func=lambda participant: f"{participant.nombres} · {participant.fecha:%d/%m/%Y}",
    )
    try:
        with get_db() as session:
            dashboard = get_dashboard_data(session, selected_evaluado.id)
    except ValueError as error:
        st.warning(str(error))
        return

    first_column, second_column, third_column = st.columns(3)
    with first_column:
        render_kpi("Nivel global", dashboard.global_level, dashboard.global_interpretation)
    with second_column:
        render_kpi("Puntaje global", f"{dashboard.global_score:.2f} / 5.00")
    with third_column:
        render_kpi("Objetivo PYME", f"{dashboard.objective:.1f} / 5.00")

    chart_column, bar_column = st.columns(2)
    with chart_column:
        st.subheader("Radar por dominio")
        st.plotly_chart(create_maturity_radar(dashboard.domains), use_container_width=True)
    with bar_column:
        st.subheader("Puntaje frente al objetivo")
        st.plotly_chart(
            create_domain_bar_chart(dashboard.domains, dashboard.objective),
            use_container_width=True,
        )

    st.subheader("Resumen por dominio")
    summary = pd.DataFrame(
        {
            "Dominio": [domain.name for domain in dashboard.domains],
            "Puntaje": [round(domain.score, 2) for domain in dashboard.domains],
            "Nivel": [domain.level for domain in dashboard.domains],
            "Brecha al objetivo": [round(domain.gap, 2) for domain in dashboard.domains],
        }
    )
    st.dataframe(summary, hide_index=True, use_container_width=True)

    strengths_column, opportunities_column = st.columns(2)
    with strengths_column:
        st.subheader("Fortalezas")
        if dashboard.strengths:
            st.markdown("\n".join(f"- {item}" for item in dashboard.strengths))
        else:
            st.caption("No se identificaron fortalezas con puntaje igual o superior a 3.5.")
    with opportunities_column:
        st.subheader("Oportunidades de mejora")
        if dashboard.opportunities:
            st.markdown("\n".join(f"- {item}" for item in dashboard.opportunities))
        else:
            st.caption("No se identificaron oportunidades con puntaje inferior a 2.5.")

    st.subheader("Recomendaciones prioritarias")
    if not dashboard.recommendations:
        st.success("No hay criterios con puntaje igual o inferior a 2.")
        return
    for recommendation in dashboard.recommendations:
        action = recommendation.action or "No se definió una acción recomendada en la matriz."
        st.markdown(
            f"**{recommendation.criterion_code} — {recommendation.criterion_name} "
            f"(nivel {recommendation.current_value}):** {action}"
        )


if __name__ == "__main__":
    main()
