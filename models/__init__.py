"""SQLAlchemy declarative base and registered persistence models."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for persistence models."""


from models.criterio import Criterio
from models.dominio import Dominio
from models.evaluado import Evaluado
from models.evaluacion import Evaluacion
from models.empresa import Empresa
from models.respuesta import Respuesta
from models.resultado import Resultado

__all__ = [
    "Base",
    "Criterio",
    "Dominio",
    "Empresa",
    "Evaluado",
    "Evaluacion",
    "Respuesta",
    "Resultado",
]
