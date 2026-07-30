"""Business operations for the singleton company profile."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import Empresa


def get_empresa(session: Session) -> Empresa | None:
    """Return the configured company, if it exists."""
    return session.scalar(select(Empresa).order_by(Empresa.id).limit(1))


def create_empresa(
    session: Session,
    *,
    nombre: str,
    sector: str | None = None,
    ciudad: str | None = None,
    numero_empleados: int | None = None,
    responsable: str | None = None,
    fecha_registro: date | None = None,
) -> Empresa:
    """Create the only company record allowed by this monotenancy application."""
    if get_empresa(session) is not None:
        raise ValueError("Ya existe una empresa configurada. Use la operación de actualización.")
    if not nombre.strip():
        raise ValueError("El nombre de la empresa es obligatorio.")
    if numero_empleados is not None and numero_empleados < 0:
        raise ValueError("El número de empleados no puede ser negativo.")

    empresa = Empresa(
        nombre=nombre.strip(),
        sector=_clean_optional_text(sector),
        ciudad=_clean_optional_text(ciudad),
        numero_empleados=numero_empleados,
        responsable=_clean_optional_text(responsable),
        fecha_registro=fecha_registro or date.today(),
    )
    session.add(empresa)
    session.flush()
    return empresa


def update_empresa(session: Session, **changes: object) -> Empresa:
    """Update the configured company with only the fields provided."""
    empresa = get_empresa(session)
    if empresa is None:
        raise ValueError("No existe una empresa para actualizar.")

    allowed_fields = {
        "nombre",
        "sector",
        "ciudad",
        "numero_empleados",
        "responsable",
        "fecha_registro",
    }
    unexpected_fields = changes.keys() - allowed_fields
    if unexpected_fields:
        raise ValueError(f"Campos no permitidos: {', '.join(sorted(unexpected_fields))}.")

    if "nombre" in changes:
        nombre = str(changes["nombre"] or "").strip()
        if not nombre:
            raise ValueError("El nombre de la empresa es obligatorio.")
        empresa.nombre = nombre

    for field_name in ("sector", "ciudad", "responsable"):
        if field_name in changes:
            setattr(empresa, field_name, _clean_optional_text(changes[field_name]))

    if "numero_empleados" in changes:
        employees = changes["numero_empleados"]
        if employees is not None and (not isinstance(employees, int) or employees < 0):
            raise ValueError("El número de empleados debe ser un entero no negativo.")
        empresa.numero_empleados = employees

    if "fecha_registro" in changes:
        registration_date = changes["fecha_registro"]
        if registration_date is not None and not isinstance(registration_date, date):
            raise ValueError("La fecha de registro debe ser una fecha válida.")
        empresa.fecha_registro = registration_date or date.today()

    session.flush()
    return empresa


def _clean_optional_text(value: object) -> str | None:
    """Normalize an optional user-entered text field."""
    if value is None:
        return None
    clean_value = str(value).strip()
    return clean_value or None
