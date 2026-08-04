"""One-time survey invitation and lifecycle model."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models import Base

if TYPE_CHECKING:
    from models.evaluado import Evaluado


class Evaluacion(Base):
    """A one-time survey accessed through a non-guessable token."""

    __tablename__ = "evaluaciones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_acceso: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="pendiente")
    evaluado_id: Mapped[int | None] = mapped_column(ForeignKey("evaluados.id"), unique=True)
    fecha_inicio: Mapped[datetime | None] = mapped_column(DateTime)
    fecha_fin: Mapped[datetime | None] = mapped_column(DateTime)

    evaluado: Mapped["Evaluado | None"] = relationship()
