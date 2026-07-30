"""Prepare complete assessment data for report exports."""

import csv
from dataclasses import dataclass
from datetime import date
from io import StringIO

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import Criterio, Dominio, Empresa, Evaluado, Respuesta
from services.resultado_service import AssessmentResult, calcular_resultados
from utils.constants import MATURITY_SCALE


@dataclass(frozen=True)
class ResponseReportRow:
    """One answered criterion formatted for all export formats."""

    code: str
    domain_name: str
    criterion_name: str
    diagnostic_question: str
    value: int
    level_label: str
    suggested_kpi: str | None
    minimum_evidence: str | None
    recommended_action: str | None


@dataclass(frozen=True)
class ReportData:
    """Complete assessment report data for a selected participant."""

    company: Empresa | None
    participant_name: str
    participant_role: str | None
    participant_department: str | None
    participant_date: date
    assessment: AssessmentResult
    response_rows: tuple[ResponseReportRow, ...]


def build_report_data(session: Session, evaluado_id: int) -> ReportData:
    """Build export-ready data only for a fully answered assessment."""
    participant = session.get(Evaluado, evaluado_id)
    if participant is None:
        raise ValueError("El evaluado solicitado no existe.")
    assessment = calcular_resultados(session, evaluado_id)
    company = session.scalar(select(Empresa).order_by(Empresa.id).limit(1))
    statement = (
        select(Criterio, Respuesta, Dominio)
        .join(Respuesta, Respuesta.criterio_id == Criterio.id)
        .join(Dominio, Dominio.id == Criterio.dominio_id)
        .where(Respuesta.evaluado_id == evaluado_id)
        .order_by(Criterio.orden)
    )
    rows = tuple(
        ResponseReportRow(
            code=criterion.codigo,
            domain_name=domain.nombre,
            criterion_name=criterion.nombre,
            diagnostic_question=criterion.pregunta_diagnostica,
            value=response.valor,
            level_label=MATURITY_SCALE[response.valor],
            suggested_kpi=criterion.kpi_sugerido,
            minimum_evidence=criterion.evidencia_minima,
            recommended_action=criterion.accion_recomendada,
        )
        for criterion, response, domain in session.execute(statement)
    )
    return ReportData(
        company=company,
        participant_name=participant.nombres,
        participant_role=participant.cargo,
        participant_department=participant.departamento,
        participant_date=participant.fecha,
        assessment=assessment,
        response_rows=rows,
    )


def build_csv_report(report_data: ReportData) -> bytes:
    """Create CSV detail for a completed assessment."""
    output = StringIO(newline="")
    writer = csv.DictWriter(
        output,
        fieldnames=(
            "Código",
            "Dominio",
            "Criterio",
            "Pregunta diagnóstica",
            "Valor",
            "Nivel",
            "KPI sugerido",
            "Evidencia mínima",
            "Acción recomendada",
        ),
    )
    writer.writeheader()
    for row in report_data.response_rows:
        writer.writerow(
            {
                "Código": row.code,
                "Dominio": row.domain_name,
                "Criterio": row.criterion_name,
                "Pregunta diagnóstica": row.diagnostic_question,
                "Valor": row.value,
                "Nivel": row.level_label,
                "KPI sugerido": row.suggested_kpi or "",
                "Evidencia mínima": row.minimum_evidence or "",
                "Acción recomendada": row.recommended_action or "",
            }
        )
    return output.getvalue().encode("utf-8-sig")
