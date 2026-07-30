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

MATURITY_RANGES: Final[tuple[tuple[float, float, str, str], ...]] = (
    (0.00, 0.49, "Inexistente", "No existe evidencia suficiente."),
    (0.50, 1.49, "Inicial", "Acciones reactivas e informales."),
    (1.50, 2.49, "Básico", "Prácticas repetibles, cobertura parcial."),
    (2.50, 3.49, "Gestionado", "Documentado, responsables, evidencia verificable."),
    (3.50, 4.49, "Optimizado", "Se mide, previene fallas, mejora periódica."),
    (4.50, 5.00, "Adaptativo", "Mejora continua y automatización proporcional."),
)


def clasificar_nivel(puntaje: float) -> tuple[str, str]:
    """Return maturity level and interpretation for a continuous score from 0 to 5."""
    if not 0.0 <= puntaje <= 5.0:
        raise ValueError("El puntaje debe estar entre 0.0 y 5.0.")

    for lower_bound, upper_bound, level, interpretation in MATURITY_RANGES:
        if lower_bound <= puntaje <= upper_bound:
            return level, interpretation

    raise ValueError("No se pudo clasificar el puntaje.")
