"""Prepare complete assessment data for report exports."""

import csv
from dataclasses import dataclass
from datetime import date
from io import StringIO
from statistics import pstdev

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import Criterio, Dominio, Empresa, Evaluacion, Evaluado, Respuesta
from services.resultado_service import AssessmentResult, calcular_resultados
from utils.constants import MATURITY_SCALE, clasificar_nivel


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


@dataclass(frozen=True)
class ConsolidatedDomainRow:
    """Company-wide average for one maturity domain."""

    name: str
    average_score: float
    level: str
    gap: float


@dataclass(frozen=True)
class ConsolidatedCriterionRow:
    """Company-wide statistics for one criterion."""

    code: str
    domain_name: str
    criterion_name: str
    average_score: float
    dispersion: float
    responses: int
    recommended_action: str | None


@dataclass(frozen=True)
class ConsolidatedReportData:
    """Export-ready company report built from all complete assessments."""

    company: Empresa | None
    generated_on: date
    total_participants: int
    completed_participants: int
    pending_participants: int
    departments: tuple[str, ...]
    global_score: float
    global_level: str
    global_interpretation: str
    objective: float
    domain_rows: tuple[ConsolidatedDomainRow, ...]
    criterion_rows: tuple[ConsolidatedCriterionRow, ...]
    strengths: tuple[str, ...]
    opportunities: tuple[str, ...]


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


def build_consolidated_report_data(session: Session, objective: float = 3.0) -> ConsolidatedReportData:
    """Build a company report from every fully answered assessment."""
    if not 0.0 <= objective <= 5.0:
        raise ValueError("El objetivo debe estar entre 0.0 y 5.0.")

    company = session.scalar(select(Empresa).order_by(Empresa.id).limit(1))
    all_participants = tuple(
        session.scalars(
            select(Evaluado)
            .join(Evaluacion, Evaluacion.evaluado_id == Evaluado.id)
            .order_by(Evaluado.id)
        )
    )
    participants = tuple(
        session.scalars(
            select(Evaluado)
            .join(Evaluacion, Evaluacion.evaluado_id == Evaluado.id)
            .where(Evaluacion.estado == "completada")
            .order_by(Evaluado.id)
        )
    )
    criteria = tuple(session.scalars(select(Criterio).order_by(Criterio.orden)))
    domains = tuple(session.scalars(select(Dominio).order_by(Dominio.orden)))
    if not all_participants:
        raise ValueError("No hay evaluaciones iniciadas para generar el reporte general.")
    if not criteria:
        raise ValueError("No hay criterios cargados en la matriz de madurez.")

    completed: list[tuple[Evaluado, AssessmentResult]] = []
    for participant in participants:
        try:
            assessment = calcular_resultados(session, participant.id, objective)
        except ValueError:
            continue
        completed.append((participant, assessment))
    if not completed:
        raise ValueError("No hay encuestas completas para generar el reporte general.")

    completed_ids = [participant.id for participant, _ in completed]
    answers_by_criterion: dict[int, list[int]] = {criterion.id: [] for criterion in criteria}
    answer_statement = select(Respuesta).where(Respuesta.evaluado_id.in_(completed_ids))
    for answer in session.scalars(answer_statement):
        answers_by_criterion[answer.criterio_id].append(answer.valor)

    criterion_rows = tuple(
        ConsolidatedCriterionRow(
            code=criterion.codigo,
            domain_name=next(domain.nombre for domain in domains if domain.id == criterion.dominio_id),
            criterion_name=criterion.nombre,
            average_score=sum(answers_by_criterion[criterion.id]) / len(answers_by_criterion[criterion.id]),
            dispersion=pstdev(answers_by_criterion[criterion.id]),
            responses=len(answers_by_criterion[criterion.id]),
            recommended_action=criterion.accion_recomendada,
        )
        for criterion in criteria
    )

    domain_scores: dict[str, list[float]] = {domain.nombre: [] for domain in domains}
    for _, assessment in completed:
        for domain_score in assessment.domain_scores:
            domain_scores[domain_score.domain_name].append(domain_score.score)
    domain_rows_list: list[ConsolidatedDomainRow] = []
    for domain in domains:
        score = sum(domain_scores[domain.nombre]) / len(domain_scores[domain.nombre])
        level, _ = clasificar_nivel(score)
        domain_rows_list.append(
            ConsolidatedDomainRow(name=domain.nombre, average_score=score, level=level, gap=objective - score)
        )

    global_score = sum(assessment.global_score for _, assessment in completed) / len(completed)
    global_level, global_interpretation = clasificar_nivel(global_score)
    strengths = tuple(row.name for row in domain_rows_list if row.average_score >= 3.5)
    opportunities = tuple(row.name for row in domain_rows_list if row.average_score < 2.5)
    departments = tuple(
        sorted({participant.departamento.strip() for participant, _ in completed if participant.departamento})
    )
    return ConsolidatedReportData(
        company=company,
        generated_on=date.today(),
        total_participants=len(all_participants),
        completed_participants=len(completed),
        pending_participants=len(all_participants) - len(completed),
        departments=departments,
        global_score=global_score,
        global_level=global_level,
        global_interpretation=global_interpretation,
        objective=objective,
        domain_rows=tuple(domain_rows_list),
        criterion_rows=criterion_rows,
        strengths=strengths,
        opportunities=opportunities,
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
