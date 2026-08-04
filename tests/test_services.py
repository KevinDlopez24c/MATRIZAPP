"""Tests for company and questionnaire business services."""

from datetime import date
import unittest

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from models import Base, Criterio, Dominio, Respuesta, Resultado
from services.empresa_service import create_empresa, get_empresa, update_empresa
from services.encuesta_service import (
    create_evaluado,
    eliminar_encuesta,
    get_avance_encuesta,
    save_respuesta,
)


class ServiceTests(unittest.TestCase):
    """Verify use cases against a temporary SQLite database."""

    def setUp(self) -> None:
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)
        domain = Dominio(nombre="Calidad de datos", peso=0.25, orden=1)
        self.session.add(domain)
        self.session.flush()
        self.criterion = Criterio(
            codigo="CAL-01",
            dominio_id=domain.id,
            nombre="Completitud",
            pregunta_diagnostica="¿Los datos están completos?",
            peso=0.03,
            orden=1,
            nivel_0_desc="No existe.",
            nivel_1_desc="Inicial.",
            nivel_2_desc="Básico.",
            nivel_3_desc="Gestionado.",
            nivel_4_desc="Optimizado.",
            nivel_5_desc="Adaptativo.",
        )
        self.session.add(self.criterion)
        self.session.commit()

    def tearDown(self) -> None:
        self.session.close()
        self.engine.dispose()

    def test_company_is_singleton_and_can_be_updated(self) -> None:
        """Only one company can be registered and its data remains editable."""
        company = create_empresa(self.session, nombre="PYME Demo", numero_empleados=10)
        self.session.commit()
        self.assertEqual(get_empresa(self.session).id, company.id)
        with self.assertRaises(ValueError):
            create_empresa(self.session, nombre="Otra empresa")
        updated = update_empresa(self.session, ciudad="Bogotá")
        self.assertEqual(updated.ciudad, "Bogotá")

    def test_answer_autosave_updates_instead_of_duplicating(self) -> None:
        """Saving the same answer again must update it and preserve uniqueness."""
        participant = create_evaluado(
            self.session,
            nombres="Ana Pérez",
            correo="ana@example.com",
            fecha=date.today(),
        )
        self.session.commit()
        first_answer = save_respuesta(
            self.session,
            evaluado_id=participant.id,
            criterio_id=self.criterion.id,
            valor=2,
        )
        self.session.commit()
        updated_answer = save_respuesta(
            self.session,
            evaluado_id=participant.id,
            criterio_id=self.criterion.id,
            valor=4,
        )
        self.session.commit()
        self.assertEqual(first_answer.id, updated_answer.id)
        self.assertEqual(updated_answer.valor, 4)
        response_count = self.session.scalar(select(func.count()).select_from(Respuesta))
        self.assertEqual(response_count, 1)
        progress = get_avance_encuesta(self.session, participant.id)
        self.assertEqual(progress.answered_criteria, 1)
        self.assertEqual(progress.total_criteria, 1)
        self.assertEqual(progress.percentage, 100.0)

    def test_participant_email_is_unique_without_case_sensitivity(self) -> None:
        """The same email cannot open two surveys through different invitation links."""
        create_evaluado(
            self.session,
            nombres="Ana Pérez",
            correo="Ana.Perez@Empresa.com",
        )
        self.session.commit()

        with self.assertRaisesRegex(ValueError, "Ya existe una encuesta"):
            create_evaluado(
                self.session,
                nombres="Ana María Pérez",
                correo="ana.perez@empresa.com",
            )

    def test_delete_survey_keeps_participant_ready_for_a_repeat(self) -> None:
        """Resetting an assessment removes answers/results but retains the participant."""
        participant = create_evaluado(
            self.session,
            nombres="Luis Gómez",
            correo="luis@example.com",
        )
        self.session.flush()
        save_respuesta(
            self.session,
            evaluado_id=participant.id,
            criterio_id=self.criterion.id,
            valor=3,
        )
        domain_id = self.criterion.dominio_id
        self.session.add(
            Resultado(
                evaluado_id=participant.id,
                dominio_id=domain_id,
                puntaje=3.0,
                nivel="Gestionado",
            )
        )
        self.session.commit()

        deletion = eliminar_encuesta(self.session, participant.id)
        self.session.commit()

        self.assertEqual(deletion.answers_deleted, 1)
        self.assertEqual(deletion.results_deleted, 1)
        self.assertIsNotNone(self.session.get(type(participant), participant.id))
        self.assertEqual(self.session.scalar(select(func.count()).select_from(Respuesta)), 0)
        self.assertEqual(self.session.scalar(select(func.count()).select_from(Resultado)), 0)
        self.assertEqual(get_avance_encuesta(self.session, participant.id).answered_criteria, 0)


if __name__ == "__main__":
    unittest.main()
