"""Maturity scale and continuous score classification rules."""

from typing import Final


MATURITY_SCALE: Final[dict[int, str]] = {
    0: "Inexistente",
    1: "Inicial",
    2: "Básico",
    3: "Gestionado",
    4: "Optimizado",
    5: "Adaptativo",
}

# Each upper bound is exclusive, except 5.0 in the final range. This ensures
# every possible weighted decimal score from 0 to 5 is classified.
MATURITY_RANGES: Final[tuple[tuple[float, float, str, str], ...]] = (
    (0.00, 0.50, "Inexistente", "No existe evidencia suficiente."),
    (0.50, 1.50, "Inicial", "Acciones reactivas e informales."),
    (1.50, 2.50, "Básico", "Prácticas repetibles, cobertura parcial."),
    (2.50, 3.50, "Gestionado", "Documentado, responsables, evidencia verificable."),
    (3.50, 4.50, "Optimizado", "Se mide, previene fallas, mejora periódica."),
    (4.50, 5.00, "Adaptativo", "Mejora continua y automatización proporcional."),
)


def clasificar_nivel(puntaje: float) -> tuple[str, str]:
    """Return maturity level and interpretation for a continuous score from 0 to 5."""
    if not 0.0 <= puntaje <= 5.0:
        raise ValueError("El puntaje debe estar entre 0.0 y 5.0.")

    for index, (lower_bound, upper_bound, level, interpretation) in enumerate(MATURITY_RANGES):
        is_last_range = index == len(MATURITY_RANGES) - 1
        if lower_bound <= puntaje < upper_bound or (is_last_range and puntaje <= upper_bound):
            return level, interpretation

    raise ValueError("No se pudo clasificar el puntaje.")
