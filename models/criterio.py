"""Criterion and maturity-rubric persistence model."""

from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models import Base

if TYPE_CHECKING:
    from models.dominio import Dominio
    from models.respuesta import Respuesta


class Criterio(Base):
    """A weighted criterion imported from the Excel maturity matrix."""

    __tablename__ = "criterios"
    __table_args__ = (UniqueConstraint("dominio_id", "orden", name="uq_criterio_dominio_orden"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    dominio_id: Mapped[int] = mapped_column(ForeignKey("dominios.id"), nullable=False)
    nombre: Mapped[str] = mapped_column(String(250), nullable=False)
    pregunta_diagnostica: Mapped[str] = mapped_column(Text, nullable=False)
    peso: Mapped[float] = mapped_column(Float, nullable=False)
    orden: Mapped[int] = mapped_column(Integer, nullable=False)
    kpi_sugerido: Mapped[str | None] = mapped_column(Text)
    evidencia_minima: Mapped[str | None] = mapped_column(Text)
    accion_recomendada: Mapped[str | None] = mapped_column(Text)
    nivel_0_desc: Mapped[str] = mapped_column(Text, nullable=False)
    nivel_1_desc: Mapped[str] = mapped_column(Text, nullable=False)
    nivel_2_desc: Mapped[str] = mapped_column(Text, nullable=False)
    nivel_3_desc: Mapped[str] = mapped_column(Text, nullable=False)
    nivel_4_desc: Mapped[str] = mapped_column(Text, nullable=False)
    nivel_5_desc: Mapped[str] = mapped_column(Text, nullable=False)

    dominio: Mapped["Dominio"] = relationship(back_populates="criterios")
    respuestas: Mapped[list["Respuesta"]] = relationship(
        back_populates="criterio",
        cascade="all, delete-orphan",
    )
