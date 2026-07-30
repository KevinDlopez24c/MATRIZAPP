"""PDF export for complete maturity assessments."""

from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from services.reporte_service import ReportData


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
        [["Puntaje", "Nivel", "Interpretación"], [f"{assessment.global_score:.2f} / 5.00", assessment.global_level, assessment.global_interpretation]],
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
    domain_table = Table(domain_rows, colWidths=[8 * cm, 2.4 * cm, 3.8 * cm, 2.4 * cm], repeatRows=1)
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
    detail_table = Table(detail_rows, colWidths=[2.2 * cm, 4.2 * cm, 7.5 * cm, 3.2 * cm], repeatRows=1)
    _apply_table_style(detail_table)
    story.append(detail_table)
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


def _bullet_text(items: tuple[str, ...], empty_text: str) -> str:
    """Build safe paragraph text for a small bullet list."""
    return "<br/>".join(f"- {item}" for item in items) if items else empty_text
