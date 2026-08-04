"""Tests for report data and PDF, Excel and CSV exports."""

from io import BytesIO
import unittest

from openpyxl import load_workbook
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from models import Base, Criterio, Dominio, Empresa, Evaluacion, Evaluado
from services.encuesta_service import save_respuesta
from services.reporte_service import build_consolidated_report_data, build_csv_report, build_report_data
from utils.export_excel import generate_consolidated_excel_report, generate_excel_report
from utils.export_pdf import generate_consolidated_pdf_report, generate_pdf_report


class ReportExportTests(unittest.TestCase):
    """Verify exports are generated from a complete assessment."""

    def test_generates_pdf_excel_and_csv(self) -> None:
        """All formats include the selected participant's completed assessment."""
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        with Session(engine) as session:
            company = Empresa(nombre="PYME Demo")
            domain = Dominio(nombre="Calidad", peso=1.0, orden=1)
            participant = Evaluado(nombres="Ana Pérez", cargo="Analista")
            session.add_all([company, domain, participant])
            session.flush()
            criterion = Criterio(
                codigo="CAL-01",
                dominio_id=domain.id,
                nombre="Completitud",
                pregunta_diagnostica="¿Los datos están completos?",
                peso=1.0,
                orden=1,
                kpi_sugerido="Completitud (%)",
                evidencia_minima="Reporte",
                accion_recomendada="Definir campos obligatorios.",
                nivel_0_desc="0",
                nivel_1_desc="1",
                nivel_2_desc="2",
                nivel_3_desc="3",
                nivel_4_desc="4",
                nivel_5_desc="5",
            )
            session.add(criterion)
            session.flush()
            save_respuesta(session, evaluado_id=participant.id, criterio_id=criterion.id, valor=3)
            session.commit()
            report_data = build_report_data(session, participant.id)

        pdf_content = generate_pdf_report(report_data)
        excel_content = generate_excel_report(report_data)
        csv_content = build_csv_report(report_data)

        self.assertTrue(pdf_content.startswith(b"%PDF"))
        workbook = load_workbook(BytesIO(excel_content), data_only=True)
        self.assertEqual(workbook["Resumen"]["B3"].value, "Ana Pérez")
        self.assertEqual(workbook["Detalle respuestas"].max_row, 2)
        self.assertIn("CAL-01", csv_content.decode("utf-8-sig"))

    def test_generates_consolidated_report_from_complete_assessments_only(self) -> None:
        """The company report averages complete surveys and reports pending ones."""
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        with Session(engine) as session:
            company = Empresa(nombre="PYME Demo")
            domain = Dominio(nombre="Calidad", peso=1.0, orden=1)
            first = Evaluado(nombres="Ana", departamento="Datos")
            second = Evaluado(nombres="Luis", departamento="Datos")
            pending = Evaluado(nombres="Eva", departamento="Ventas")
            session.add_all([
                company,
                domain,
                first,
                second,
                pending,
                Evaluacion(token_acceso="report-first", estado="completada", evaluado=first),
                Evaluacion(token_acceso="report-second", estado="completada", evaluado=second),
                Evaluacion(token_acceso="report-pending", estado="en_progreso", evaluado=pending),
            ])
            session.flush()
            criterion = Criterio(
                codigo="CAL-01", dominio_id=domain.id, nombre="Completitud",
                pregunta_diagnostica="Pregunta", peso=1.0, orden=1,
                accion_recomendada="Mejorar.", nivel_0_desc="0", nivel_1_desc="1",
                nivel_2_desc="2", nivel_3_desc="3", nivel_4_desc="4", nivel_5_desc="5",
            )
            session.add(criterion)
            session.flush()
            save_respuesta(session, evaluado_id=first.id, criterio_id=criterion.id, valor=2)
            save_respuesta(session, evaluado_id=second.id, criterio_id=criterion.id, valor=4)
            session.commit()
            report = build_consolidated_report_data(session)

        self.assertEqual(report.completed_participants, 2)
        self.assertEqual(report.pending_participants, 1)
        self.assertEqual(report.global_score, 3.0)
        self.assertEqual(report.criterion_rows[0].dispersion, 1.0)
        self.assertTrue(generate_consolidated_pdf_report(report).startswith(b"%PDF"))
        workbook = load_workbook(BytesIO(generate_consolidated_excel_report(report)), data_only=True)
        self.assertEqual(workbook["Resumen empresa"]["B5"].value, 2)


if __name__ == "__main__":
    unittest.main()
