"""Aggregate dashboard data across all completed assessments."""

from collections import Counter, defaultdict
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import Evaluacion, Evaluado
from services.dashboard_service import DomainDashboardItem
from services.resultado_service import AssessmentResult, calcular_resultados
from utils.constants import MATURITY_SCALE, clasificar_nivel


@dataclass(frozen=True)
class ParticipantResultSummary:
    """Compact completed-assessment summary for comparison tables."""

    participant_name: str
    assessment_date: str
    global_score: float
    global_level: str


@dataclass(frozen=True)
class FrequentFinding:
    """One repeated strength, opportunity or recommendation."""

    label: str
    count: int


@dataclass(frozen=True)
class GeneralDashboardData:
    """Presentation-ready aggregation of all completed assessments."""

    total_participants: int
    completed_assessments: int
    completion_percentage: float
    average_global_score: float | None
    average_global_level: str | None
    average_domains: tuple[DomainDashboardItem, ...]
    level_distribution: tuple[tuple[str, int], ...]
    participant_results: tuple[ParticipantResultSummary, ...]
    frequent_strengths: tuple[FrequentFinding, ...]
    frequent_opportunities: tuple[FrequentFinding, ...]
    frequent_recommendations: tuple[FrequentFinding, ...]


def get_general_dashboard_data(session: Session, objective: float = 3.0) -> GeneralDashboardData:
    """Aggregate all fully answered assessments without including partial surveys."""
    all_participants = list(
        session.scalars(
            select(Evaluado)
            .join(Evaluacion, Evaluacion.evaluado_id == Evaluado.id)
            .order_by(Evaluado.fecha.desc(), Evaluado.id.desc())
        )
    )
    participants = list(
        session.scalars(
            select(Evaluado)
            .join(Evaluacion, Evaluacion.evaluado_id == Evaluado.id)
            .where(Evaluacion.estado == "completada")
            .order_by(Evaluado.fecha.desc(), Evaluado.id.desc())
        )
    )
    completed: list[tuple[Evaluado, AssessmentResult]] = []
    for participant in participants:
        try:
            completed.append((participant, calcular_resultados(session, participant.id, objective)))
        except ValueError as error:
            if "La encuesta debe estar completa" not in str(error):
                raise

    completed_count = len(completed)
    completion_percentage = (completed_count / len(all_participants) * 100) if all_participants else 0.0
    if not completed:
        return GeneralDashboardData(
            total_participants=len(all_participants),
            completed_assessments=0,
            completion_percentage=completion_percentage,
            average_global_score=None,
            average_global_level=None,
            average_domains=(),
            level_distribution=tuple((level, 0) for level in MATURITY_SCALE.values()),
            participant_results=(),
            frequent_strengths=(),
            frequent_opportunities=(),
            frequent_recommendations=(),
        )

    global_scores = [assessment.global_score for _, assessment in completed]
    average_global_score = sum(global_scores) / completed_count
    average_global_level, _ = clasificar_nivel(average_global_score)
    domain_scores: dict[str, list[float]] = defaultdict(list)
    domain_gaps: dict[str, list[float]] = defaultdict(list)
    domain_levels: dict[str, str] = {}
    level_distribution = Counter(assessment.global_level for _, assessment in completed)
    strengths = Counter()
    opportunities = Counter()
    recommendations = Counter()
    participant_results: list[ParticipantResultSummary] = []

    for participant, assessment in completed:
        participant_results.append(
            ParticipantResultSummary(
                participant_name=participant.nombres,
                assessment_date=participant.fecha.strftime("%d/%m/%Y"),
                global_score=assessment.global_score,
                global_level=assessment.global_level,
            )
        )
        strengths.update(assessment.strengths)
        opportunities.update(assessment.opportunities)
        recommendations.update(
            f"{recommendation.criterion_code} - {recommendation.criterion_name}: "
            f"{recommendation.action or 'Sin acción registrada.'}"
            for recommendation in assessment.recommendations
        )
        for domain in assessment.domain_scores:
            domain_scores[domain.domain_name].append(domain.score)
            domain_gaps[domain.domain_name].append(domain.gap)
            domain_levels[domain.domain_name] = domain.level

    average_domains = tuple(
        DomainDashboardItem(
            name=name,
            score=sum(scores) / len(scores),
            level=clasificar_nivel(sum(scores) / len(scores))[0],
            gap=sum(domain_gaps[name]) / len(domain_gaps[name]),
        )
        for name, scores in domain_scores.items()
    )
    return GeneralDashboardData(
        total_participants=len(all_participants),
        completed_assessments=completed_count,
        completion_percentage=completion_percentage,
        average_global_score=average_global_score,
        average_global_level=average_global_level,
        average_domains=average_domains,
        level_distribution=tuple((level, level_distribution[level]) for level in MATURITY_SCALE.values()),
        participant_results=tuple(participant_results),
        frequent_strengths=_top_findings(strengths),
        frequent_opportunities=_top_findings(opportunities),
        frequent_recommendations=_top_findings(recommendations),
    )


def _top_findings(counter: Counter[str], limit: int = 5) -> tuple[FrequentFinding, ...]:
    """Return the most common findings in a stable presentation structure."""
    return tuple(FrequentFinding(label=label, count=count) for label, count in counter.most_common(limit))
