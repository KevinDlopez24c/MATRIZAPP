"""Maturity-domain persistence model."""

from typing import TYPE_CHECKING

from sqlalchemy import Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models import Base

if TYPE_CHECKING:
    from models.criterio import Criterio
    from models.resultado import Resultado


class Dominio(Base):
    """A weighted grouping of maturity criteria."""

    __tablename__ = "dominios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text)
    peso: Mapped[float] = mapped_column(Float, nullable=False)
    orden: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)

    criterios: Mapped[list["Criterio"]] = relationship(
        back_populates="dominio",
        cascade="all, delete-orphan",
        order_by="Criterio.orden",
    )
    resultados: Mapped[list["Resultado"]] = relationship(back_populates="dominio")
