"""Tests for aggregate maturity dashboard calculations."""

import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from models import Base, Criterio, Dominio, Evaluacion, Evaluado
from services.dashboard_general_service import get_general_dashboard_data
from services.encuesta_service import save_respuesta


class GeneralDashboardServiceTests(unittest.TestCase):
    """Ensure consolidated results exclude incomplete questionnaires."""

    def test_aggregates_only_complete_assessments(self) -> None:
        """Only complete participants affect averages, distributions and findings."""
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        with Session(engine) as session:
            domain = Dominio(nombre="Calidad", peso=1.0, orden=1)
            session.add(domain)
            session.flush()
            criterion = Criterio(
                codigo="CAL-01",
                dominio_id=domain.id,
                nombre="Completitud",
                pregunta_diagnostica="Pregunta",
                peso=1.0,
                orden=1,
                accion_recomendada="Definir campos obligatorios.",
                nivel_0_desc="0",
                nivel_1_desc="1",
                nivel_2_desc="2",
                nivel_3_desc="3",
                nivel_4_desc="4",
                nivel_5_desc="5",
            )
            first = Evaluado(nombres="Ana")
            second = Evaluado(nombres="Bruno")
            incomplete = Evaluado(nombres="Carla")
            session.add_all([
                criterion,
                first,
                second,
                incomplete,
                Evaluacion(token_acceso="token-first", estado="completada", evaluado=first),
                Evaluacion(token_acceso="token-second", estado="completada", evaluado=second),
                Evaluacion(token_acceso="token-third", estado="en_progreso", evaluado=incomplete),
            ])
            session.flush()
            save_respuesta(session, evaluado_id=first.id, criterio_id=criterion.id, valor=4)
            save_respuesta(session, evaluado_id=second.id, criterio_id=criterion.id, valor=2)
            session.commit()

            dashboard = get_general_dashboard_data(session)

        self.assertEqual(dashboard.total_participants, 3)
        self.assertEqual(dashboard.completed_assessments, 2)
        self.assertAlmostEqual(dashboard.completion_percentage, 66.6666666, places=4)
        self.assertEqual(dashboard.average_global_score, 3.0)
        self.assertEqual(dashboard.average_global_level, "Gestionado")
        self.assertEqual(dashboard.average_domains[0].score, 3.0)
        self.assertEqual(dict(dashboard.level_distribution)["Optimizado"], 1)
        self.assertEqual(dict(dashboard.level_distribution)["Básico"], 1)
        self.assertEqual(len(dashboard.participant_results), 2)
        self.assertEqual(dashboard.frequent_recommendations[0].count, 1)


if __name__ == "__main__":
    unittest.main()
