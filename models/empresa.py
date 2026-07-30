"""Company configuration persistence model."""

from datetime import date

from sqlalchemy import Date, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from models import Base


class Empresa(Base):
    """The assessed company; the application will enforce a single record."""

    __tablename__ = "empresas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    sector: Mapped[str | None] = mapped_column(String(100))
    ciudad: Mapped[str | None] = mapped_column(String(100))
    numero_empleados: Mapped[int | None] = mapped_column(Integer)
    responsable: Mapped[str | None] = mapped_column(String(150))
    fecha_registro: Mapped[date] = mapped_column(Date, nullable=False, default=date.today)
