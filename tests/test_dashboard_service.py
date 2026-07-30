"""Tests for dashboard data preparation."""

import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from models import Base, Criterio, Dominio, Evaluado
from services.dashboard_service import get_dashboard_data
from services.encuesta_service import save_respuesta


class DashboardServiceTests(unittest.TestCase):
    """Ensure dashboard values are a direct view of weighted results."""

    def test_builds_domain_data_and_gaps(self) -> None:
        """Dashboard output keeps calculated scores and objective gaps intact."""
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        with Session(engine) as session:
            domain = Dominio(nombre="Calidad", peso=1.0, orden=1)
            participant = Evaluado(nombres="Ana")
            session.add_all([domain, participant])
            session.flush()
            criterion = Criterio(
                codigo="CAL-01",
                dominio_id=domain.id,
                nombre="Completitud",
                pregunta_diagnostica="Pregunta",
                peso=1.0,
                orden=1,
                accion_recomendada="Mejorar completitud.",
                nivel_0_desc="0",
                nivel_1_desc="1",
                nivel_2_desc="2",
                nivel_3_desc="3",
                nivel_4_desc="4",
                nivel_5_desc="5",
            )
            session.add(criterion)
            session.flush()
            save_respuesta(session, evaluado_id=participant.id, criterio_id=criterion.id, valor=4)
            session.commit()

            dashboard = get_dashboard_data(session, participant.id, objective=3.0)

        self.assertEqual(dashboard.global_score, 4.0)
        self.assertEqual(dashboard.global_level, "Optimizado")
        self.assertEqual(len(dashboard.domains), 1)
        self.assertEqual(dashboard.domains[0].gap, -1.0)
        self.assertIn("Calidad", dashboard.strengths)


if __name__ == "__main__":
    unittest.main()
