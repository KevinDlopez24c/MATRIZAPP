"""Business operations for participants and questionnaire answers."""

from dataclasses import dataclass
from datetime import date, datetime
import re

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from models import Criterio, Dominio, Evaluado, Respuesta, Resultado


@dataclass(frozen=True)
class SurveyProgress:
    """Completion summary for one participant's questionnaire."""

    answered_criteria: int
    total_criteria: int

    @property
    def percentage(self) -> float:
        """Return completion percentage, safe for an empty matrix."""
        if self.total_criteria == 0:
            return 0.0
        return (self.answered_criteria / self.total_criteria) * 100


@dataclass(frozen=True)
class SurveyDeletion:
    """Count of participant assessment records removed during a reset."""

    answers_deleted: int
    results_deleted: int


def create_evaluado(
    session: Session,
    *,
    nombres: str,
    correo: str,
    cargo: str | None = None,
    departamento: str | None = None,
    fecha: date | None = None,
) -> Evaluado:
    """Register a questionnaire participant."""
    if not nombres.strip():
        raise ValueError("Los nombres del evaluado son obligatorios.")
    normalized_email = _normalize_email(correo)
    existing = session.scalar(select(Evaluado).where(Evaluado.correo == normalized_email))
    if existing is not None:
        raise ValueError(
            "Ya existe una encuesta asociada a este correo electrónico. "
            "Solicite al evaluador que la reinicie si necesita responderla nuevamente."
        )
    evaluado = Evaluado(
        nombres=nombres.strip(),
        correo=normalized_email,
        cargo=_clean_optional_text(cargo),
        departamento=_clean_optional_text(departamento),
        fecha=fecha or date.today(),
    )
    session.add(evaluado)
    session.flush()
    return evaluado


def list_evaluados(session: Session) -> list[Evaluado]:
    """List registered participants from newest to oldest."""
    return list(session.scalars(select(Evaluado).order_by(Evaluado.fecha.desc(), Evaluado.id.desc())))


def list_dominios(session: Session) -> list[Dominio]:
    """List maturity domains in the Excel source order."""
    return list(session.scalars(select(Dominio).order_by(Dominio.orden)))


def get_criterios_por_dominio(session: Session, dominio_id: int) -> list[Criterio]:
    """List the ordered criteria belonging to a selected domain."""
    if session.get(Dominio, dominio_id) is None:
        raise ValueError("El dominio solicitado no existe.")
    statement = select(Criterio).where(Criterio.dominio_id == dominio_id).order_by(Criterio.orden)
    return list(session.scalars(statement))


def save_respuesta(
    session: Session,
    *,
    evaluado_id: int,
    criterio_id: int,
    valor: int,
) -> Respuesta:
    """Create or update an answer so each criterion has one saved value per participant."""
    if not isinstance(valor, int) or isinstance(valor, bool) or not 0 <= valor <= 5:
        raise ValueError("La respuesta debe ser un valor entero entre 0 y 5.")
    if session.get(Evaluado, evaluado_id) is None:
        raise ValueError("El evaluado solicitado no existe.")
    if session.get(Criterio, criterio_id) is None:
        raise ValueError("El criterio solicitado no existe.")

    statement = select(Respuesta).where(
        Respuesta.evaluado_id == evaluado_id,
        Respuesta.criterio_id == criterio_id,
    )
    respuesta = session.scalar(statement)
    if respuesta is None:
        respuesta = Respuesta(evaluado_id=evaluado_id, criterio_id=criterio_id, valor=valor)
        session.add(respuesta)
    else:
        respuesta.valor = valor
        respuesta.fecha_respuesta = datetime.now()
    session.flush()
    return respuesta


def get_avance_encuesta(session: Session, evaluado_id: int) -> SurveyProgress:
    """Calculate the saved-answer progress for a participant."""
    if session.get(Evaluado, evaluado_id) is None:
        raise ValueError("El evaluado solicitado no existe.")
    total_criteria = session.scalar(select(func.count()).select_from(Criterio)) or 0
    answered_criteria = (
        session.scalar(
            select(func.count()).select_from(Respuesta).where(Respuesta.evaluado_id == evaluado_id)
        )
        or 0
    )
    return SurveyProgress(answered_criteria=answered_criteria, total_criteria=total_criteria)


def get_respuestas_por_criterio(session: Session, evaluado_id: int) -> dict[int, Respuesta]:
    """Return saved answers indexed by criterion ID for presentation use."""
    if session.get(Evaluado, evaluado_id) is None:
        raise ValueError("El evaluado solicitado no existe.")
    statement = select(Respuesta).where(Respuesta.evaluado_id == evaluado_id)
    return {answer.criterio_id: answer for answer in session.scalars(statement)}


def eliminar_encuesta(session: Session, evaluado_id: int) -> SurveyDeletion:
    """Delete one participant's answers and calculated results, preserving their profile."""
    if session.get(Evaluado, evaluado_id) is None:
        raise ValueError("El evaluado solicitado no existe.")
    deleted_results = session.execute(delete(Resultado).where(Resultado.evaluado_id == evaluado_id))
    deleted_answers = session.execute(delete(Respuesta).where(Respuesta.evaluado_id == evaluado_id))
    session.flush()
    return SurveyDeletion(
        answers_deleted=deleted_answers.rowcount or 0,
        results_deleted=deleted_results.rowcount or 0,
    )


def _clean_optional_text(value: str | None) -> str | None:
    """Normalize an optional user-entered text field."""
    if value is None:
        return None
    clean_value = value.strip()
    return clean_value or None


def _normalize_email(value: str) -> str:
    """Validate and normalize the unique participant email address."""
    email = value.strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ValueError("Ingrese un correo electrónico válido.")
    return email
