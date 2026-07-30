"""Import maturity domains and criteria from the thesis Excel matrix."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import openpyxl
from sqlalchemy import select
from sqlalchemy.orm import Session

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.database import get_db, init_db
from models import Criterio, Dominio

SHEET_NAME = "Matriz completa"
HEADER_ROW = 4
REQUIRED_HEADERS = {
    "ID",
    "Dominio",
    "Peso dominio",
    "Peso criterio",
    "Criterio",
    "Pregunta diagnóstica",
    "KPI sugerido",
    "Evidencia mínima",
    "Nivel 0 - Inexistente",
    "Nivel 1 - Inicial",
    "Nivel 2 - Básico",
    "Nivel 3 - Gestionado",
    "Nivel 4 - Optimizado",
    "Nivel 5 - Adaptativo",
    "Acción mínima recomendada",
}


@dataclass(frozen=True)
class CriterionRecord:
    """Validated source row ready for persistence."""

    code: str
    domain_name: str
    domain_weight: float
    criterion_weight: float
    name: str
    diagnostic_question: str
    suggested_kpi: str | None
    minimum_evidence: str | None
    level_descriptions: tuple[str, str, str, str, str, str]
    recommended_action: str | None
    order: int


def _text(value: object, field_name: str, row_number: int, required: bool = True) -> str | None:
    """Convert a worksheet value to clean text and validate required values."""
    if value is None or not str(value).strip():
        if required:
            raise ValueError(f"Fila {row_number}: falta el campo requerido '{field_name}'.")
        return None
    return str(value).strip()


def _number(value: object, field_name: str, row_number: int) -> float:
    """Validate a numeric source value."""
    try:
        return float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"Fila {row_number}: '{field_name}' debe ser numérico.") from error


def read_matrix(excel_path: Path) -> list[CriterionRecord]:
    """Read and validate the matrix worksheet without modifying the workbook."""
    if not excel_path.is_file():
        raise FileNotFoundError(f"No se encontró el archivo Excel: {excel_path}")

    workbook = openpyxl.load_workbook(excel_path, read_only=True, data_only=True)
    if SHEET_NAME not in workbook.sheetnames:
        raise ValueError(f"El Excel debe incluir la hoja '{SHEET_NAME}'.")

    sheet = workbook[SHEET_NAME]
    headers = {
        str(sheet.cell(HEADER_ROW, column).value).strip(): column
        for column in range(1, sheet.max_column + 1)
        if sheet.cell(HEADER_ROW, column).value is not None
    }
    missing_headers = REQUIRED_HEADERS - headers.keys()
    if missing_headers:
        missing = ", ".join(sorted(missing_headers))
        raise ValueError(f"Faltan encabezados requeridos en la fila {HEADER_ROW}: {missing}.")

    records: list[CriterionRecord] = []
    codes: set[str] = set()
    domain_weights: dict[str, float] = {}
    for row_number in range(HEADER_ROW + 1, sheet.max_row + 1):
        code_value = sheet.cell(row_number, headers["ID"]).value
        if code_value is None or not str(code_value).strip():
            continue

        code = _text(code_value, "ID", row_number)
        assert code is not None
        if code in codes:
            raise ValueError(f"Fila {row_number}: el código '{code}' está duplicado.")
        codes.add(code)

        domain_name = _text(sheet.cell(row_number, headers["Dominio"]).value, "Dominio", row_number)
        assert domain_name is not None
        domain_weight = _number(
            sheet.cell(row_number, headers["Peso dominio"]).value,
            "Peso dominio",
            row_number,
        )
        if not 0 < domain_weight <= 1:
            raise ValueError(f"Fila {row_number}: 'Peso dominio' debe estar entre 0 y 1.")
        if domain_name in domain_weights and domain_weights[domain_name] != domain_weight:
            raise ValueError(f"Fila {row_number}: el peso del dominio '{domain_name}' es inconsistente.")
        domain_weights[domain_name] = domain_weight

        criterion_weight = _number(
            sheet.cell(row_number, headers["Peso criterio"]).value,
            "Peso criterio",
            row_number,
        )
        if not 0 < criterion_weight <= 1:
            raise ValueError(f"Fila {row_number}: 'Peso criterio' debe estar entre 0 y 1.")

        descriptions = tuple(
            _text(sheet.cell(row_number, headers[f"Nivel {level} - {label}"]).value, f"Nivel {level}", row_number)
            for level, label in enumerate(
                ("Inexistente", "Inicial", "Básico", "Gestionado", "Optimizado", "Adaptativo")
            )
        )
        records.append(
            CriterionRecord(
                code=code,
                domain_name=domain_name,
                domain_weight=domain_weight,
                criterion_weight=criterion_weight,
                name=_text(sheet.cell(row_number, headers["Criterio"]).value, "Criterio", row_number) or "",
                diagnostic_question=_text(
                    sheet.cell(row_number, headers["Pregunta diagnóstica"]).value,
                    "Pregunta diagnóstica",
                    row_number,
                ) or "",
                suggested_kpi=_text(
                    sheet.cell(row_number, headers["KPI sugerido"]).value,
                    "KPI sugerido",
                    row_number,
                    required=False,
                ),
                minimum_evidence=_text(
                    sheet.cell(row_number, headers["Evidencia mínima"]).value,
                    "Evidencia mínima",
                    row_number,
                    required=False,
                ),
                level_descriptions=descriptions,  # type: ignore[arg-type]
                recommended_action=_text(
                    sheet.cell(row_number, headers["Acción mínima recomendada"]).value,
                    "Acción mínima recomendada",
                    row_number,
                    required=False,
                ),
                order=len(records) + 1,
            )
        )

    if not records:
        workbook.close()
        raise ValueError("La hoja 'Matriz completa' no contiene criterios para importar.")
    workbook.close()
    return records


def seed_records(session: Session, records: Iterable[CriterionRecord]) -> tuple[int, int]:
    """Upsert domains and criteria using an explicitly injected session."""
    domain_cache: dict[str, Dominio] = {}
    criteria_count = 0
    for record in records:
        domain = domain_cache.get(record.domain_name)
        if domain is None:
            domain = session.scalar(select(Dominio).where(Dominio.nombre == record.domain_name))
            if domain is None:
                domain = Dominio(nombre=record.domain_name, peso=record.domain_weight, orden=len(domain_cache) + 1)
                session.add(domain)
                session.flush()
            else:
                domain.peso = record.domain_weight
                domain.orden = len(domain_cache) + 1
            domain_cache[record.domain_name] = domain

        criterion = session.scalar(select(Criterio).where(Criterio.codigo == record.code))
        if criterion is None:
            criterion = Criterio(codigo=record.code, dominio_id=domain.id)
            session.add(criterion)

        criterion.dominio_id = domain.id
        criterion.nombre = record.name
        criterion.pregunta_diagnostica = record.diagnostic_question
        criterion.peso = record.criterion_weight
        criterion.orden = record.order
        criterion.kpi_sugerido = record.suggested_kpi
        criterion.evidencia_minima = record.minimum_evidence
        criterion.accion_recomendada = record.recommended_action
        (
            criterion.nivel_0_desc,
            criterion.nivel_1_desc,
            criterion.nivel_2_desc,
            criterion.nivel_3_desc,
            criterion.nivel_4_desc,
            criterion.nivel_5_desc,
        ) = record.level_descriptions
        criteria_count += 1

    return len(domain_cache), criteria_count


def main() -> None:
    """Run the matrix import from the command line."""
    parser = argparse.ArgumentParser(description="Importa la matriz de madurez desde Excel.")
    parser.add_argument("--excel-path", type=Path, required=True, help="Ruta del archivo .xlsx fuente.")
    arguments = parser.parse_args()

    records = read_matrix(arguments.excel_path)
    init_db()
    with get_db() as session:
        domains, criteria = seed_records(session, records)
    print(f"Importación completada: {domains} dominios y {criteria} criterios procesados.")


if __name__ == "__main__":
    main()
