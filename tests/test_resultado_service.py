"""Tests for weighted maturity calculations."""

import unittest

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from models import Base, Criterio, Dominio, Evaluado, Resultado
from services.encuesta_service import save_respuesta
from services.resultado_service import calcular_resultados, calcular_y_guardar_resultados


class ResultServiceTests(unittest.TestCase):
    """Verify exact weighted score behavior and persistence."""

    def setUp(self) -> None:
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)
        first_domain = Dominio(nombre="Calidad", peso=0.5, orden=1)
        second_domain = Dominio(nombre="Gobierno", peso=0.5, orden=2)
        self.session.add_all([first_domain, second_domain])
        self.session.flush()
        self.criteria = [
            self._criterion("CAL-01", first_domain.id, 0.25, 1),
            self._criterion("CAL-02", first_domain.id, 0.25, 2),
            self._criterion("GOB-01", second_domain.id, 0.25, 3),
            self._criterion("GOB-02", second_domain.id, 0.25, 4),
        ]
        self.participant = Evaluado(nombres="Caso de prueba")
        self.session.add_all([*self.criteria, self.participant])
        self.session.commit()

    def tearDown(self) -> None:
        self.session.close()
        self.engine.dispose()

    @staticmethod
    def _criterion(code: str, domain_id: int, weight: float, order: int) -> Criterio:
        return Criterio(
            codigo=code,
            dominio_id=domain_id,
            nombre=code,
            pregunta_diagnostica="Pregunta",
            peso=weight,
            orden=order,
            accion_recomendada="Aplicar acción.",
            nivel_0_desc="0",
            nivel_1_desc="1",
            nivel_2_desc="2",
            nivel_3_desc="3",
            nivel_4_desc="4",
            nivel_5_desc="5",
        )

    def test_requires_a_complete_survey(self) -> None:
        """A partial questionnaire cannot yield a maturity result."""
        with self.assertRaises(ValueError):
            calcular_resultados(self.session, self.participant.id)

    def test_calculates_and_persists_weighted_scores(self) -> None:
        """Domain and global scores follow the documented weighted formulas."""
        for criterion, value in zip(self.criteria, (2, 4, 4, 5), strict=True):
            save_respuesta(
                self.session,
                evaluado_id=self.participant.id,
                criterio_id=criterion.id,
                valor=value,
            )
        self.session.commit()
        result = calcular_y_guardar_resultados(self.session, self.participant.id)
        self.session.commit()

        self.assertAlmostEqual(result.global_score, 3.75)
        self.assertEqual(result.global_level, "Optimizado")
        self.assertAlmostEqual(result.domain_scores[0].score, 3.0)
        self.assertAlmostEqual(result.domain_scores[1].score, 4.5)
        self.assertIn("CAL-01 — CAL-01", result.opportunities)
        self.assertEqual(len(result.recommendations), 1)
        self.assertEqual(self.session.scalar(select(func.count()).select_from(Resultado)), 2)


if __name__ == "__main__":
    unittest.main()
