"""Weighted maturity-score calculations and result persistence."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import Criterio, Dominio, Evaluado, Respuesta, Resultado
from utils.constants import clasificar_nivel


@dataclass(frozen=True)
class DomainScore:
    """Calculated result for one maturity domain."""

    domain_id: int
    domain_name: str
    score: float
    level: str
    interpretation: str
    gap: float


@dataclass(frozen=True)
class Recommendation:
    """Action proposed for a low-scoring criterion."""

    criterion_code: str
    criterion_name: str
    current_value: int
    action: str | None


@dataclass(frozen=True)
class AssessmentResult:
    """Complete weighted assessment outcome for a participant."""

    evaluado_id: int
    global_score: float
    global_level: str
    global_interpretation: str
    domain_scores: tuple[DomainScore, ...]
    strengths: tuple[str, ...]
    opportunities: tuple[str, ...]
    recommendations: tuple[Recommendation, ...]


def calcular_resultados(session: Session, evaluado_id: int, objective: float = 3.0) -> AssessmentResult:
    """Calculate weighted maturity results for a fully answered questionnaire."""
    if not 0.0 <= objective <= 5.0:
        raise ValueError("El objetivo debe estar entre 0.0 y 5.0.")
    if session.get(Evaluado, evaluado_id) is None:
        raise ValueError("El evaluado solicitado no existe.")

    domains = list(session.scalars(select(Dominio).order_by(Dominio.orden)))
    criteria = list(session.scalars(select(Criterio).order_by(Criterio.orden)))
    answers = {
        answer.criterio_id: answer
        for answer in session.scalars(select(Respuesta).where(Respuesta.evaluado_id == evaluado_id))
    }
    missing_criteria = [criterion.codigo for criterion in criteria if criterion.id not in answers]
    if missing_criteria:
        raise ValueError(
            "La encuesta debe estar completa antes de calcular resultados. "
            f"Faltan {len(missing_criteria)} criterios."
        )
    if not criteria:
        raise ValueError("No hay criterios cargados en la matriz de madurez.")

    domain_scores: list[DomainScore] = []
    strengths: list[str] = []
    opportunities: list[str] = []
    recommendations: list[Recommendation] = []
    criteria_by_domain: dict[int, list[Criterio]] = {}
    for criterion in criteria:
        criteria_by_domain.setdefault(criterion.dominio_id, []).append(criterion)
        answer = answers[criterion.id]
        if answer.valor >= 3.5:
            strengths.append(f"{criterion.codigo} — {criterion.nombre}")
        elif answer.valor < 2.5:
            opportunities.append(f"{criterion.codigo} — {criterion.nombre}")
        if answer.valor <= 2:
            recommendations.append(
                Recommendation(
                    criterion_code=criterion.codigo,
                    criterion_name=criterion.nombre,
                    current_value=answer.valor,
                    action=criterion.accion_recomendada,
                )
            )

    for domain in domains:
        domain_criteria = criteria_by_domain.get(domain.id, [])
        if not domain_criteria:
            raise ValueError(f"El dominio '{domain.nombre}' no tiene criterios.")
        weight_sum = sum(criterion.peso for criterion in domain_criteria)
        score = sum(answers[criterion.id].valor * criterion.peso for criterion in domain_criteria) / weight_sum
        level, interpretation = clasificar_nivel(score)
        domain_scores.append(
            DomainScore(
                domain_id=domain.id,
                domain_name=domain.nombre,
                score=score,
                level=level,
                interpretation=interpretation,
                gap=objective - score,
            )
        )
        if score >= 3.5:
            strengths.append(domain.nombre)
        elif score < 2.5:
            opportunities.append(domain.nombre)

    global_score = sum(answers[criterion.id].valor * criterion.peso for criterion in criteria)
    global_level, global_interpretation = clasificar_nivel(global_score)
    return AssessmentResult(
        evaluado_id=evaluado_id,
        global_score=global_score,
        global_level=global_level,
        global_interpretation=global_interpretation,
        domain_scores=tuple(domain_scores),
        strengths=tuple(strengths),
        opportunities=tuple(opportunities),
        recommendations=tuple(recommendations),
    )


def calcular_y_guardar_resultados(
    session: Session,
    evaluado_id: int,
    objective: float = 3.0,
) -> AssessmentResult:
    """Calculate and upsert domain results for a participant."""
    assessment = calcular_resultados(session, evaluado_id, objective)
    for domain_score in assessment.domain_scores:
        result = session.scalar(
            select(Resultado).where(
                Resultado.evaluado_id == evaluado_id,
                Resultado.dominio_id == domain_score.domain_id,
            )
        )
        if result is None:
            result = Resultado(evaluado_id=evaluado_id, dominio_id=domain_score.domain_id)
            session.add(result)
        result.puntaje = domain_score.score
        result.nivel = domain_score.level
        result.observacion = domain_score.interpretation
    session.flush()
    return assessment
