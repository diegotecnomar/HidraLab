import unittest
from selectividad import resolver

class SelectividadTests(unittest.TestCase):
    def test_prensa(self):
        result = resolver('5 · Prensa hidráulica', [10, 250, 12000, .1, 15000])
        self.assertIn('480.00 N', result)
        self.assertIn('2.500 m', result)
        self.assertIn('312.50 cm²', result)

    def test_fuente(self):
        result = resolver('7 · Fuente: continuidad y Bernoulli', [150, 50, 12, 9.75, 1000])
        self.assertIn('0.023562 m³/s', result)
        self.assertIn('1.333 m/s', result)
        self.assertIn('1.668 bar', result)

    def test_carrera(self):
        result = resolver('3 · Carrera a partir del consumo', [100, 20, 15, 583, 20, 1.01325])
        self.assertIn('121.75 mm', result)

    def test_invalid_diameters(self):
        with self.assertRaises(ValueError):
            resolver('2 · Fuerzas de un cilindro', [50, 50, 6])
