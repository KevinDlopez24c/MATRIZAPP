"""Aggregate dashboard for all completed maturity assessments."""

import pandas as pd
import streamlit as st

from components.cards import render_empty_state, render_kpi
from components.access import require_admin
from components.charts import create_domain_bar_chart, create_level_distribution_chart, create_maturity_radar
from config.database import get_db, init_db
from services.dashboard_general_service import FrequentFinding, get_general_dashboard_data
from utils.helpers import load_css


def main() -> None:
    """Render consolidated maturity insights for every completed assessment."""
    init_db()
    load_css()
    if not require_admin():
        st.stop()
    st.title("Dashboard general")
    st.caption("Consolidado de todas las encuestas completas registradas en la plataforma.")

    with get_db() as session:
        dashboard = get_general_dashboard_data(session)
    if dashboard.total_participants == 0:
        render_empty_state("Aún no hay evaluados registrados para consolidar resultados.")
        return

    first_column, second_column, third_column, fourth_column = st.columns(4)
    with first_column:
        render_kpi("Evaluados", str(dashboard.total_participants))
    with second_column:
        render_kpi("Encuestas completas", str(dashboard.completed_assessments))
    with third_column:
        render_kpi("Finalización", f"{dashboard.completion_percentage:.0f} %")
    with fourth_column:
        render_kpi(
            "Madurez promedio",
            f"{dashboard.average_global_score:.2f} / 5" if dashboard.average_global_score is not None else "Sin datos",
            dashboard.average_global_level,
        )
    if dashboard.completed_assessments == 0:
        st.warning("Aún no hay encuestas completas. Complete los 37 criterios de un evaluado para ver el consolidado.")
        return

    radar_column, bars_column = st.columns(2)
    with radar_column:
        st.subheader("Madurez promedio por dominio")
        st.plotly_chart(create_maturity_radar(dashboard.average_domains), use_container_width=True)
    with bars_column:
        st.subheader("Promedio frente al objetivo")
        st.plotly_chart(create_domain_bar_chart(dashboard.average_domains, 3.0), use_container_width=True)

    st.subheader("Distribución de niveles globales")
    st.plotly_chart(create_level_distribution_chart(dashboard.level_distribution), use_container_width=True)

    st.subheader("Resultados por evaluado")
    participant_table = pd.DataFrame(
        {
            "Evaluado": [result.participant_name for result in dashboard.participant_results],
            "Fecha": [result.assessment_date for result in dashboard.participant_results],
            "Puntaje global": [round(result.global_score, 2) for result in dashboard.participant_results],
            "Nivel": [result.global_level for result in dashboard.participant_results],
        }
    )
    st.dataframe(participant_table, hide_index=True, use_container_width=True)

    first_column, second_column, third_column = st.columns(3)
    with first_column:
        _render_findings("Fortalezas más frecuentes", dashboard.frequent_strengths, "No hay fortalezas registradas.")
    with second_column:
        _render_findings(
            "Oportunidades más frecuentes",
            dashboard.frequent_opportunities,
            "No hay oportunidades registradas.",
        )
    with third_column:
        _render_findings(
            "Recomendaciones prioritarias",
            dashboard.frequent_recommendations,
            "No hay recomendaciones prioritarias.",
        )


def _render_findings(title: str, findings: tuple[FrequentFinding, ...], empty_message: str) -> None:
    """Render a compact ranked list of repeated consolidated findings."""
    st.subheader(title)
    if not findings:
        st.caption(empty_message)
        return
    st.markdown("\n".join(f"- {finding.label} ({finding.count})" for finding in findings))


if __name__ == "__main__":
    main()
