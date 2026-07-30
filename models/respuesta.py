"""Criterion answer persistence model."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models import Base

if TYPE_CHECKING:
    from models.criterio import Criterio
    from models.evaluado import Evaluado


class Respuesta(Base):
    """Discrete maturity answer for one criterion and one participant."""

    __tablename__ = "respuestas"
    __table_args__ = (
        UniqueConstraint("evaluado_id", "criterio_id", name="uq_respuesta_evaluado_criterio"),
        CheckConstraint("valor >= 0 AND valor <= 5", name="ck_respuesta_valor_rango"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    evaluado_id: Mapped[int] = mapped_column(ForeignKey("evaluados.id"), nullable=False)
    criterio_id: Mapped[int] = mapped_column(ForeignKey("criterios.id"), nullable=False)
    valor: Mapped[int] = mapped_column(Integer, nullable=False)
    fecha_respuesta: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.now,
    )

    evaluado: Mapped["Evaluado"] = relationship(back_populates="respuestas")
    criterio: Mapped["Criterio"] = relationship(back_populates="respuestas")
