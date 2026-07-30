"""Calculated domain-result persistence model."""

from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models import Base

if TYPE_CHECKING:
    from models.dominio import Dominio
    from models.evaluado import Evaluado


class Resultado(Base):
    """Persisted calculated score for one participant and one domain."""

    __tablename__ = "resultados"
    __table_args__ = (
        UniqueConstraint("evaluado_id", "dominio_id", name="uq_resultado_evaluado_dominio"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    evaluado_id: Mapped[int] = mapped_column(ForeignKey("evaluados.id"), nullable=False)
    dominio_id: Mapped[int] = mapped_column(ForeignKey("dominios.id"), nullable=False)
    puntaje: Mapped[float] = mapped_column(Float, nullable=False)
    nivel: Mapped[str] = mapped_column(String(30), nullable=False)
    observacion: Mapped[str | None] = mapped_column(Text)

    evaluado: Mapped["Evaluado"] = relationship(back_populates="resultados")
    dominio: Mapped["Dominio"] = relationship(back_populates="resultados")
