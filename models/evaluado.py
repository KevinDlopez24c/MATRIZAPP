"""Assessment participant persistence model."""

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models import Base

if TYPE_CHECKING:
    from models.respuesta import Respuesta
    from models.resultado import Resultado


class Evaluado(Base):
    """A person who answers one maturity assessment."""

    __tablename__ = "evaluados"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombres: Mapped[str] = mapped_column(String(150), nullable=False)
    correo: Mapped[str | None] = mapped_column(String(254), unique=True, index=True)
    cargo: Mapped[str | None] = mapped_column(String(120))
    departamento: Mapped[str | None] = mapped_column(String(120))
    fecha: Mapped[date] = mapped_column(Date, nullable=False, default=date.today)

    respuestas: Mapped[list["Respuesta"]] = relationship(
        back_populates="evaluado",
        cascade="all, delete-orphan",
    )
    resultados: Mapped[list["Resultado"]] = relationship(
        back_populates="evaluado",
        cascade="all, delete-orphan",
    )
