import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fisica import pascal, continuidad, bernoulli

class PhysicsTests(unittest.TestCase):
    def test_pascal(self):
        r=pascal({'F₁ (N)': '100', 'A₁ (cm²)': '10', 'A₂ (cm²)': '100'})
        self.assertAlmostEqual(r['Fuerza F₂'][0], 1000)
        self.assertAlmostEqual(r['Presión transmitida'][0], 1)
    def test_continuity(self):
        r=continuidad({'Diámetro D₁ (mm)': '50', 'Diámetro D₂ (mm)': '25', 'Velocidad v₁ (m/s)': '1'})
        self.assertAlmostEqual(r['Velocidad v₂'][0], 4)
    def test_bernoulli(self):
        r=bernoulli({'Presión p₁ (bar)': '2', 'Densidad ρ (kg/m³)': '1000', 'Velocidad v₁ (m/s)': '1', 'Velocidad v₂ (m/s)': '4', 'Altura z₁ (m)': '0', 'Altura z₂ (m)': '0'})
        self.assertAlmostEqual(r['Presión p₂'][0], 1.925)
    def test_negative_diameter(self):
        with self.assertRaises(ValueError): continuidad({'Diámetro D₁ (mm)': '50', 'Diámetro D₂ (mm)': '0', 'Velocidad v₁ (m/s)': '1'})
    def test_hydrostatic_height(self):
        r=bernoulli({'Presión p₁ (bar)': '1', 'Densidad ρ (kg/m³)': '1000', 'Velocidad v₁ (m/s)': '0', 'Velocidad v₂ (m/s)': '0', 'Altura z₁ (m)': '10', 'Altura z₂ (m)': '0'})
        self.assertAlmostEqual(r['Presión p₂'][0], 1.981)
