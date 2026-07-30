"""Download page for complete assessment reports."""

import streamlit as st

from components.cards import render_empty_state
from config.database import get_db, init_db
from services.encuesta_service import list_evaluados
from services.reporte_service import build_csv_report, build_report_data
from utils.export_excel import generate_excel_report
from utils.export_pdf import generate_pdf_report
from utils.helpers import load_css


def main() -> None:
    """Render download actions for PDF, Excel and CSV reports."""
    init_db()
    load_css()
    st.title("Reportes")
    st.caption("Descargue los resultados de una encuesta completa en PDF, Excel o CSV.")

    with get_db() as session:
        evaluados = list_evaluados(session)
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
