"""PDF export for complete maturity assessments."""

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import LongTable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from services.reporte_service import ConsolidatedReportData, ReportData


TABLE_CELL_STYLE = ParagraphStyle(
    name="TableCell",
    fontName="Helvetica",
    fontSize=8,
    leading=10,
    textColor=colors.HexColor("#17324D"),
    spaceAfter=0,
    spaceBefore=0,
)
TABLE_HEADER_STYLE = ParagraphStyle(
    name="TableHeader",
    parent=TABLE_CELL_STYLE,
    fontName="Helvetica-Bold",
    textColor=colors.white,
)


def generate_pdf_report(report_data: ReportData) -> bytes:
    """Generate a polished PDF report in memory."""
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
        title="Reporte de madurez en gestión de datos",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"], textColor=colors.HexColor("#0B3C6F")))
    styles.add(ParagraphStyle(name="Section", parent=styles["Heading2"], textColor=colors.HexColor("#0B3C6F")))
    styles.add(ParagraphStyle(name="Center", parent=styles["Normal"], alignment=TA_CENTER))
    story = [Paragraph("Reporte de madurez en gestión de datos", styles["ReportTitle"])]
    story.append(Spacer(1, 0.3 * cm))
    company_name = report_data.company.nombre if report_data.company else "Empresa no registrada"
    story.append(Paragraph(f"<b>Empresa:</b> {company_name}", styles["Normal"]))
    story.append(Paragraph(f"<b>Evaluado:</b> {report_data.participant_name}", styles["Normal"]))
    story.append(Paragraph(f"<b>Fecha:</b> {report_data.participant_date:%d/%m/%Y}", styles["Normal"]))
    story.append(Spacer(1, 0.35 * cm))

    assessment = report_data.assessment
    story.append(Paragraph("Resultado global", styles["Section"]))
    global_table = Table(
        _wrap_table_rows([
            ["Puntaje", "Nivel", "Interpretación"],
            [f"{assessment.global_score:.2f} / 5.00", assessment.global_level, assessment.global_interpretation],
        ]),
        colWidths=[3 * cm, 3.5 * cm, 10 * cm],
    )
    _apply_table_style(global_table)
    story.extend([global_table, Spacer(1, 0.35 * cm)])

    story.append(Paragraph("Resultados por dominio", styles["Section"]))
    domain_rows = [["Dominio", "Puntaje", "Nivel", "Brecha"]]
    domain_rows.extend(
        [domain.domain_name, f"{domain.score:.2f}", domain.level, f"{domain.gap:.2f}"]
        for domain in assessment.domain_scores
    )
    domain_table = Table(_wrap_table_rows(domain_rows), colWidths=[8 * cm, 2.4 * cm, 3.8 * cm, 2.4 * cm], repeatRows=1)
    _apply_table_style(domain_table)
    story.extend([domain_table, Spacer(1, 0.35 * cm)])

    story.append(Paragraph("Fortalezas", styles["Section"]))
    story.append(Paragraph(_bullet_text(assessment.strengths, "No se identificaron fortalezas."), styles["Normal"]))
    story.append(Paragraph("Oportunidades de mejora", styles["Section"]))
    story.append(Paragraph(_bullet_text(assessment.opportunities, "No se identificaron oportunidades."), styles["Normal"]))
    story.append(Paragraph("Recomendaciones", styles["Section"]))
    recommendations = tuple(
        f"{item.criterion_code} - {item.criterion_name}: {item.action or 'Sin acción registrada.'}"
        for item in assessment.recommendations
    )
    story.append(Paragraph(_bullet_text(recommendations, "No se identificaron recomendaciones prioritarias."), styles["Normal"]))

    story.append(PageBreak())
    story.append(Paragraph("Detalle de respuestas", styles["Section"]))
    detail_rows = [["Código", "Dominio", "Criterio", "Nivel"]]
    detail_rows.extend(
        [row.code, row.domain_name, row.criterion_name, f"{row.value} - {row.level_label}"]
        for row in report_data.response_rows
    )
    detail_table = LongTable(
        _wrap_table_rows(detail_rows),
        colWidths=[2.0 * cm, 4.0 * cm, 7.7 * cm, 3.4 * cm],
        repeatRows=1,
        splitByRow=1,
    )
    _apply_table_style(detail_table)
    story.append(detail_table)
    document.build(story)
    return buffer.getvalue()


def generate_consolidated_pdf_report(report_data: ConsolidatedReportData) -> bytes:
    """Generate a company-wide PDF with participation and aggregate results."""
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=1.5 * cm, leftMargin=1.5 * cm,
        topMargin=1.5 * cm, bottomMargin=1.5 * cm,
        title="Reporte general de madurez en gestión de datos",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="CompanyTitle", parent=styles["Title"], textColor=colors.HexColor("#0B3C6F")))
    styles.add(ParagraphStyle(name="CompanySection", parent=styles["Heading2"], textColor=colors.HexColor("#0B3C6F")))
    company_name = report_data.company.nombre if report_data.company else "Empresa no registrada"
    story = [
        Paragraph("Reporte general de madurez en gestión de datos", styles["CompanyTitle"]),
        Spacer(1, 0.3 * cm),
        Paragraph(f"<b>Empresa:</b> {company_name}", styles["Normal"]),
        Paragraph(f"<b>Fecha:</b> {report_data.generated_on:%d/%m/%Y}", styles["Normal"]),
        Paragraph(
            f"<b>Participación:</b> {report_data.completed_participants} encuestas completas de "
            f"{report_data.total_participants} evaluados ({report_data.pending_participants} pendientes)",
            styles["Normal"],
        ),
        Spacer(1, 0.35 * cm),
        Paragraph("Resultado global de la empresa", styles["CompanySection"]),
    ]
    global_table = Table(
        _wrap_table_rows([
            ["Puntaje", "Nivel", "Interpretación"],
            [f"{report_data.global_score:.2f} / 5.00", report_data.global_level, report_data.global_interpretation],
        ]),
        colWidths=[3 * cm, 3.5 * cm, 10 * cm],
    )
    _apply_table_style(global_table)
    story.extend([global_table, Spacer(1, 0.35 * cm), Paragraph("Promedio por dominio", styles["CompanySection"])])
    domain_rows = [["Dominio", "Promedio", "Nivel", "Brecha"]]
    domain_rows.extend([row.name, f"{row.average_score:.2f}", row.level, f"{row.gap:.2f}"] for row in report_data.domain_rows)
    domain_table = Table(_wrap_table_rows(domain_rows), colWidths=[8 * cm, 2.4 * cm, 3.8 * cm, 2.4 * cm], repeatRows=1)
    _apply_table_style(domain_table)
    story.extend([
        domain_table,
        Spacer(1, 0.35 * cm),
        Paragraph("Fortalezas", styles["CompanySection"]),
        Paragraph(_bullet_text(report_data.strengths, "No se identificaron fortalezas consolidadas."), styles["Normal"]),
        Paragraph("Oportunidades de mejora", styles["CompanySection"]),
        Paragraph(_bullet_text(report_data.opportunities, "No se identificaron oportunidades consolidadas."), styles["Normal"]),
        PageBreak(),
        Paragraph("Promedios por criterio", styles["CompanySection"]),
    ])
    criterion_rows = [["Código", "Dominio", "Criterio", "Promedio", "Dispersión"]]
    criterion_rows.extend([
        row.code, row.domain_name, row.criterion_name, f"{row.average_score:.2f}", f"{row.dispersion:.2f}"
    ] for row in report_data.criterion_rows)
    criterion_table = LongTable(
        _wrap_table_rows(criterion_rows),
        colWidths=[1.7 * cm, 3.8 * cm, 7.0 * cm, 2.3 * cm, 2.3 * cm],
        repeatRows=1,
        splitByRow=1,
    )
    _apply_table_style(criterion_table)
    story.append(criterion_table)
    document.build(story)
    return buffer.getvalue()


def _apply_table_style(table: Table) -> None:
    """Apply consistent institutional formatting to a ReportLab table."""
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B3C6F")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D7E5F5")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F9FF")]),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )


def _wrap_table_rows(rows: list[list[object]]) -> list[list[Paragraph]]:
    """Wrap long cell content onto multiple lines instead of overlapping columns."""
    wrapped: list[list[Paragraph]] = []
    for row_index, row in enumerate(rows):
        style = TABLE_HEADER_STYLE if row_index == 0 else TABLE_CELL_STYLE
        wrapped.append(
            [Paragraph(escape(str(value if value is not None else "")), style) for value in row]
        )
    return wrapped


def _bullet_text(items: tuple[str, ...], empty_text: str) -> str:
    """Build safe paragraph text for a small bullet list."""
    return "<br/>".join(f"- {item}" for item in items) if items else empty_text
