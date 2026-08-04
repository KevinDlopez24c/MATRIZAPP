"""One-time invitation, completion and reset operations."""

from datetime import datetime
from secrets import token_urlsafe

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from models import Evaluacion, Evaluado
from services.encuesta_service import create_evaluado, eliminar_encuesta


def create_invitation(session: Session) -> Evaluacion:
    """Create a new public one-time survey link."""
    invitation = Evaluacion(token_acceso=token_urlsafe(32), estado="pendiente")
    session.add(invitation)
    session.flush()
    return invitation


def get_evaluation_by_token(session: Session, token: str) -> Evaluacion | None:
    """Find a survey invitation from its public token."""
    return session.scalar(select(Evaluacion).where(Evaluacion.token_acceso == token))


def list_evaluations(session: Session) -> list[Evaluacion]:
    """List invitations with their participant data for the administrator."""
    statement = select(Evaluacion).options(selectinload(Evaluacion.evaluado)).order_by(Evaluacion.id.desc())
    return list(session.scalars(statement))


def list_completed_evaluados(session: Session) -> list[Evaluado]:
    """Return only participants whose survey was explicitly finalized."""
    statement = (
        select(Evaluado)
        .join(Evaluacion, Evaluacion.evaluado_id == Evaluado.id)
        .where(Evaluacion.estado == "completada")
        .order_by(Evaluado.fecha.desc(), Evaluado.id.desc())
    )
    return list(session.scalars(statement))


def start_evaluation(session: Session, token: str, **participant_data: object) -> Evaluacion:
    """Attach participant data to a pending invitation and begin it once."""
    evaluation = get_evaluation_by_token(session, token)
    if evaluation is None or evaluation.estado == "completada":
        raise ValueError("Este enlace ya no está disponible.")
    if evaluation.evaluado_id is None:
        evaluation.evaluado = create_evaluado(session, **participant_data)
    evaluation.estado = "en_progreso"
    evaluation.fecha_inicio = evaluation.fecha_inicio or datetime.now()
    session.flush()
    return evaluation


def complete_evaluation(session: Session, evaluation_id: int) -> None:
    """Lock a survey after its final results have been calculated."""
    evaluation = session.get(Evaluacion, evaluation_id)
    if evaluation is None:
        raise ValueError("La evaluación solicitada no existe.")
    evaluation.estado = "completada"
    evaluation.fecha_fin = datetime.now()
    session.flush()


def reset_evaluation(session: Session, evaluation_id: int) -> Evaluacion:
    """Delete current survey data and issue a fresh one-time token."""
    evaluation = session.get(Evaluacion, evaluation_id)
    if evaluation is None or evaluation.evaluado_id is None:
        raise ValueError("La evaluación solicitada no existe o aún no tiene evaluado.")
    participant = evaluation.evaluado
    evaluation.evaluado = None
    session.flush()
    eliminar_encuesta(session, participant.id)
    session.delete(participant)
    evaluation.token_acceso = token_urlsafe(32)
    evaluation.estado = "pendiente"
    evaluation.fecha_inicio = None
    evaluation.fecha_fin = None
    session.flush()
    return evaluation
