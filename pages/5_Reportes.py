"""Download page for complete assessment reports."""

import streamlit as st

from components.cards import render_empty_state
from components.access import require_admin
from config.database import get_db, init_db
from services.evaluacion_service import list_completed_evaluados
from services.reporte_service import build_consolidated_report_data, build_csv_report, build_report_data
from utils.export_excel import generate_consolidated_excel_report, generate_excel_report
from utils.export_pdf import generate_consolidated_pdf_report, generate_pdf_report
from utils.helpers import load_css


def main() -> None:
    """Render download actions for PDF, Excel and CSV reports."""
    init_db()
    load_css()
    if not require_admin():
        st.stop()
    st.title("Reportes")
    st.caption("Descargue los resultados de una encuesta completa en PDF, Excel o CSV.")

    st.subheader("Reporte general de la empresa")
    try:
        with get_db() as session:
            consolidated = build_consolidated_report_data(session)
    except ValueError as error:
        st.info(str(error))
    else:
        first_metric, second_metric, third_metric = st.columns(3)
        with first_metric:
            st.metric("Nivel global", consolidated.global_level)
        with second_metric:
            st.metric("Puntaje global", f"{consolidated.global_score:.2f} / 5.00")
        with third_metric:
            st.metric("Participación", f"{consolidated.completed_participants} / {consolidated.total_participants}")
        if consolidated.pending_participants:
            st.warning(
                f"El consolidado incluye solo encuestas completas. "
                f"Hay {consolidated.pending_participants} evaluación(es) pendiente(s)."
            )
        general_pdf, general_excel = st.columns(2)
        with general_pdf:
            st.download_button(
                "Descargar reporte general PDF",
                data=generate_consolidated_pdf_report(consolidated),
                file_name="reporte_general_madurez_empresa.pdf",
                mime="application/pdf",
                type="primary",
            )
        with general_excel:
            st.download_button(
                "Descargar reporte general Excel",
                data=generate_consolidated_excel_report(consolidated),
                file_name="reporte_general_madurez_empresa.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

    st.divider()
    st.subheader("Reportes individuales")

    with get_db() as session:
        evaluados = list_completed_evaluados(session)
    if not evaluados:
        render_empty_state("No hay evaluados registrados para generar reportes.")
        return
    selected_evaluado = st.selectbox(
        "Evaluado",
        evaluados,
        format_func=lambda participant: f"{participant.nombres} · {participant.fecha:%d/%m/%Y}",
    )
    try:
        with get_db() as session:
            report_data = build_report_data(session, selected_evaluado.id)
    except ValueError as error:
        st.warning(str(error))
        return

    safe_name = "_".join(selected_evaluado.nombres.lower().split())
    st.success("La encuesta está completa y los reportes están listos para descargar.")
    first_column, second_column, third_column = st.columns(3)
    with first_column:
        st.download_button(
            "Descargar PDF",
            data=generate_pdf_report(report_data),
            file_name=f"reporte_madurez_{safe_name}.pdf",
            mime="application/pdf",
            type="primary",
        )
    with second_column:
        st.download_button(
            "Descargar Excel",
            data=generate_excel_report(report_data),
            file_name=f"reporte_madurez_{safe_name}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    with third_column:
        st.download_button(
            "Descargar CSV",
            data=build_csv_report(report_data),
            file_name=f"respuestas_madurez_{safe_name}.csv",
            mime="text/csv",
        )


if __name__ == "__main__":
    main()
