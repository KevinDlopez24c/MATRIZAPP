"""Tests for Excel matrix parsing and idempotent persistence."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from openpyxl import Workbook
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from models import Base, Criterio, Dominio
from scripts.seed_from_excel import HEADER_ROW, REQUIRED_HEADERS, read_matrix, seed_records


class SeedFromExcelTests(unittest.TestCase):
    """Verify the Excel source is validated and can be imported repeatedly."""

    def _create_matrix(self, path: Path) -> None:
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Matriz completa"
        headers = list(REQUIRED_HEADERS)
        for column, header in enumerate(headers, start=1):
            sheet.cell(HEADER_ROW, column, header)
        values = {
            "ID": "CAL-01",
            "Dominio": "Calidad de datos",
            "Peso dominio": 0.25,
            "Peso criterio": 0.03,
            "Criterio": "Completitud",
            "Pregunta diagnóstica": "¿Los datos requeridos están completos?",
            "KPI sugerido": "Completitud (%)",
            "Evidencia mínima": "Reporte de calidad",
            "Nivel 0 - Inexistente": "No existe.",
            "Nivel 1 - Inicial": "Inicial.",
            "Nivel 2 - Básico": "Básico.",
            "Nivel 3 - Gestionado": "Gestionado.",
            "Nivel 4 - Optimizado": "Optimizado.",
            "Nivel 5 - Adaptativo": "Adaptativo.",
            "Acción mínima recomendada": "Definir campos obligatorios.",
        }
        for column, header in enumerate(headers, start=1):
            sheet.cell(HEADER_ROW + 1, column, values[header])
        workbook.save(path)

    def test_imports_and_updates_a_matrix(self) -> None:
        """A repeated import must retain one domain and one criterion."""
        with TemporaryDirectory() as temporary_directory:
            matrix_path = Path(temporary_directory) / "matrix.xlsx"
            self._create_matrix(matrix_path)
            records = read_matrix(matrix_path)
            engine = create_engine("sqlite:///:memory:")
            Base.metadata.create_all(engine)
            with Session(engine) as session:
                self.assertEqual(seed_records(session, records), (1, 1))
                session.commit()
                self.assertEqual(seed_records(session, records), (1, 1))
                session.commit()
                self.assertEqual(session.scalar(select(func.count()).select_from(Dominio)), 1)
                self.assertEqual(session.scalar(select(func.count()).select_from(Criterio)), 1)


if __name__ == "__main__":
    unittest.main()
