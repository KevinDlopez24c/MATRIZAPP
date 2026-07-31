"""Excel export for complete maturity assessments."""

from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from services.reporte_service import ConsolidatedReportData, ReportData

HEADER_FILL = PatternFill("solid", fgColor="0B3C6F")
HEADER_FONT = Font(color="FFFFFF", bold=True)


def generate_excel_report(report_data: ReportData) -> bytes:
    """Generate a readable two-sheet Excel report in memory."""
    workbook = Workbook()
    summary = workbook.active
    summary.title = "Resumen"
    summary.append(["Reporte de madurez en gestión de datos"])
    summary.append(["Empresa", report_data.company.nombre if report_data.company else "Empresa no registrada"])
    summary.append(["Evaluado", report_data.participant_name])
    summary.append(["Fecha", report_data.participant_date])
    summary.append([])
    summary.append(["Puntaje global", report_data.assessment.global_score])
    summary.append(["Nivel global", report_data.assessment.global_level])
    summary.append(["Interpretación", report_data.assessment.global_interpretation])
    summary.append([])
    summary.append(["Dominio", "Puntaje", "Nivel", "Brecha al objetivo"])
    for domain in report_data.assessment.domain_scores:
        summary.append([domain.domain_name, domain.score, domain.level, domain.gap])
    _style_sheet(summary)
    summary["A1"].fill = PatternFill(fill_type=None)
    summary["A1"].font = Font(color="0B3C6F", bold=True, size=14)
    for cell in summary[10]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
    summary["B6"].number_format = "0.00"
    for row_number in range(11, summary.max_row + 1):
        summary.cell(row_number, 2).number_format = "0.00"
        summary.cell(row_number, 4).number_format = "0.00"

    detail = workbook.create_sheet("Detalle respuestas")
    detail.append(
        [
            "Código",
            "Dominio",
            "Criterio",
            "Pregunta diagnóstica",
            "Valor",
            "Nivel",
            "KPI sugerido",
            "Evidencia mínima",
            "Acción recomendada",
        ]
    )
    for row in report_data.response_rows:
        detail.append(
            [
                row.code,
                row.domain_name,
                row.criterion_name,
                row.diagnostic_question,
                row.value,
                row.level_label,
                row.suggested_kpi,
                row.minimum_evidence,
                row.recommended_action,
            ]
        )
    _style_sheet(detail)
    detail.freeze_panes = "A2"

    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def generate_consolidated_excel_report(report_data: ConsolidatedReportData) -> bytes:
    """Generate a multi-sheet company-wide maturity report."""
    workbook = Workbook()
    summary = workbook.active
    summary.title = "Resumen empresa"
    summary.append(["Reporte general de madurez en gestión de datos"])
    summary.append(["Empresa", report_data.company.nombre if report_data.company else "Empresa no registrada"])
    summary.append(["Fecha de generación", report_data.generated_on])
    summary.append(["Evaluados registrados", report_data.total_participants])
    summary.append(["Encuestas completas", report_data.completed_participants])
    summary.append(["Encuestas pendientes", report_data.pending_participants])
    summary.append(["Departamentos representados", ", ".join(report_data.departments) or "Sin información"])
    summary.append([])
    summary.append(["Puntaje global", report_data.global_score])
    summary.append(["Nivel global", report_data.global_level])
    summary.append(["Interpretación", report_data.global_interpretation])
    summary.append([])
    summary.append(["Dominio", "Promedio", "Nivel", "Brecha al objetivo"])
    for row in report_data.domain_rows:
        summary.append([row.name, row.average_score, row.level, row.gap])
    _style_sheet(summary)
    summary["A1"].fill = PatternFill(fill_type=None)
    summary["A1"].font = Font(color="0B3C6F", bold=True, size=14)
    for cell in summary[13]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
    for row_number in range(14, summary.max_row + 1):
        summary.cell(row_number, 2).number_format = "0.00"
        summary.cell(row_number, 4).number_format = "0.00"

    detail = workbook.create_sheet("Promedios por criterio")
    detail.append(["Código", "Dominio", "Criterio", "Promedio", "Dispersión", "Respuestas", "Acción recomendada"])
    for row in report_data.criterion_rows:
        detail.append([
            row.code, row.domain_name, row.criterion_name, row.average_score,
            row.dispersion, row.responses, row.recommended_action,
        ])
    _style_sheet(detail)
    detail.freeze_panes = "A2"
    for row_number in range(2, detail.max_row + 1):
        detail.cell(row_number, 4).number_format = "0.00"
        detail.cell(row_number, 5).number_format = "0.00"

    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _style_sheet(sheet: object) -> None:
    """Apply header and practical-width formatting to an OpenPyXL worksheet."""
    header = next(sheet.iter_rows(min_row=1, max_row=1))
    for cell in header:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
    for column_cells in sheet.columns:
        values = [len(str(cell.value or "")) for cell in column_cells]
        width = min(max(values, default=10) + 2, 42)
        sheet.column_dimensions[get_column_letter(column_cells[0].column)].width = width
