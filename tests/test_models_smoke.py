"""Smoke checks for the Etapa 1 SQLAlchemy model mappings."""

from datetime import date

from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models import Base, Criterio, Dominio, Evaluado, Respuesta


def _criterion(dominio_id: int) -> Criterio:
    return Criterio(
        codigo="CAL-01",
        dominio_id=dominio_id,
        nombre="Completitud",
        pregunta_diagnostica="¿Los datos requeridos están completos?",
        peso=0.03,
        orden=1,
        nivel_0_desc="No existe.",
        nivel_1_desc="Inicial.",
        nivel_2_desc="Básico.",
        nivel_3_desc="Gestionado.",
        nivel_4_desc="Optimizado.",
        nivel_5_desc="Adaptativo.",
    )


def run_smoke_test() -> None:
    """Create a temporary schema and validate core model constraints."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    expected_tables = {"empresas", "dominios", "criterios", "evaluados", "respuestas", "resultados"}
    assert expected_tables.issubset(set(inspect(engine).get_table_names()))

    with Session(engine) as session:
        domain = Dominio(nombre="Calidad", peso=0.25, orden=1)
        participant = Evaluado(nombres="Persona de prueba", fecha=date.today())
        session.add_all([domain, participant])
        session.flush()

        criterion = _criterion(domain.id)
        session.add(criterion)
        session.flush()
        session.add(Respuesta(evaluado_id=participant.id, criterio_id=criterion.id, valor=3))
        session.commit()

        session.add(Respuesta(evaluado_id=participant.id, criterio_id=criterion.id, valor=4))
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
        else:
            raise AssertionError("La restricción única de respuesta no se aplicó.")


if __name__ == "__main__":
    run_smoke_test()
    print("Model smoke test passed.")
