"""Tests for the one-time public invitation lifecycle."""

import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from models import Base, Criterio, Dominio
from services.encuesta_service import save_respuesta
from services.evaluacion_service import (
    complete_evaluation,
    create_invitation,
    get_evaluation_by_token,
    reset_evaluation,
    start_evaluation,
)


class EvaluationLifecycleTests(unittest.TestCase):
    """Ensure one-time links are locked and can be safely reset."""

    def test_reset_invalidates_link_and_removes_participant_data(self) -> None:
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        with Session(engine) as session:
            domain = Dominio(nombre="Calidad", peso=1.0, orden=1)
            session.add(domain)
            session.flush()
            criterion = Criterio(
                codigo="CAL-01", dominio_id=domain.id, nombre="Completitud",
                pregunta_diagnostica="Pregunta", peso=1.0, orden=1,
                nivel_0_desc="0", nivel_1_desc="1", nivel_2_desc="2",
                nivel_3_desc="3", nivel_4_desc="4", nivel_5_desc="5",
            )
            session.add(criterion)
            invitation = create_invitation(session)
            original_token = invitation.token_acceso
            started = start_evaluation(session, original_token, nombres="Ana", correo="ana@example.com")
            save_respuesta(
                session,
                evaluado_id=started.evaluado_id,
                criterio_id=criterion.id,
                valor=3,
            )
            complete_evaluation(session, started.id)
            reset = reset_evaluation(session, started.id)
            session.commit()

            self.assertEqual(reset.estado, "pendiente")
            self.assertIsNone(reset.evaluado_id)
            self.assertNotEqual(reset.token_acceso, original_token)
            self.assertIsNone(get_evaluation_by_token(session, original_token))


if __name__ == "__main__":
    unittest.main()
