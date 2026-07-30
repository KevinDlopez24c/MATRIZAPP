"""Dashboard-oriented views of calculated assessment results."""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from services.resultado_service import AssessmentResult, Recommendation, calcular_resultados


@dataclass(frozen=True)
class DomainDashboardItem:
    """Presentation-ready score for a maturity domain."""

    name: str
    score: float
    level: str
    gap: float


@dataclass(frozen=True)
class DashboardData:
    """All values required by the maturity-results dashboard."""

    global_score: float
    global_level: str
    global_interpretation: str
    objective: float
    domains: tuple[DomainDashboardItem, ...]
    strengths: tuple[str, ...]
    opportunities: tuple[str, ...]
    recommendations: tuple[Recommendation, ...]


def get_dashboard_data(session: Session, evaluado_id: int, objective: float = 3.0) -> DashboardData:
    """Calculate and transform an assessment into dashboard-ready values."""
    result: AssessmentResult = calcular_resultados(session, evaluado_id, objective)
    domains = tuple(
        DomainDashboardItem(
            name=domain_score.domain_name,
            score=domain_score.score,
            level=domain_score.level,
            gap=domain_score.gap,
        )
        for domain_score in result.domain_scores
    )
    return DashboardData(
        global_score=result.global_score,
        global_level=result.global_level,
        global_interpretation=result.global_interpretation,
        objective=objective,
        domains=domains,
        strengths=result.strengths,
        opportunities=result.opportunities,
        recommendations=result.recommendations,
    )
