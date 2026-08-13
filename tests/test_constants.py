"""Tests for continuous maturity score classification."""

import unittest

from utils.constants import clasificar_nivel


class MaturityClassificationTests(unittest.TestCase):
    """Weighted scores must always map to one maturity level."""

    def test_classifies_values_inside_former_range_gaps(self) -> None:
        self.assertEqual(clasificar_nivel(0.495)[0], "Inexistente")
        self.assertEqual(clasificar_nivel(1.496)[0], "Inicial")
        self.assertEqual(clasificar_nivel(2.496)[0], "Básico")
        self.assertEqual(clasificar_nivel(3.496)[0], "Gestionado")
        self.assertEqual(clasificar_nivel(4.496)[0], "Optimizado")

    def test_classifies_the_upper_limit(self) -> None:
        self.assertEqual(clasificar_nivel(5.0)[0], "Adaptativo")


if __name__ == "__main__":
    unittest.main()
