import math
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import PRESETS, calculate, validate

class ModelTests(unittest.TestCase):
    def test_double_acting(self):
        p = PRESETS['Neumática · cilindro de doble efecto']
        r = calculate(p)
        self.assertAlmostEqual(r['force_out'], 600000 * math.pi * 0.04**2 / 4)
        self.assertLess(r['force_in'], r['force_out'])
        self.assertGreater(r['speed_in'], r['speed_out'])
        self.assertAlmostEqual(r['time_out'] * r['speed_out'], 0.1)
    def test_hydraulic_pressure(self):
        p = PRESETS['Hidráulica · prensa']
        self.assertAlmostEqual(calculate(p)['required_pressure'], 10000 / (math.pi * 0.08**2 / 4) / 1e5)
    def test_bad_values(self):
        for change in ({'flow':0}, {'rod':40}, {'pressure':float('nan')}, {'load':-1}):
            p = dict(PRESETS['Neumática · cilindro de doble efecto'], **change)
            with self.assertRaises(ValueError): validate(p)

if __name__ == '__main__': unittest.main()

class CircuitTests(unittest.TestCase):
    def test_valve_and_connections(self):
        from model import circuit_direction
        c = {'Fuente':'P', 'Cámara posterior':'A', 'Cámara del vástago':'B', 'Escape / depósito':'R', 'Segundo escape':'S'}
        self.assertEqual(circuit_direction('Doble efecto', '5/2', c, True)[0], 1)
        self.assertEqual(circuit_direction('Doble efecto', '5/2', c, False)[0], -1)
        self.assertEqual(circuit_direction('Doble efecto', '3/2', c, True)[0], 0)
        c['Fuente'] = 'A'
        self.assertEqual(circuit_direction('Doble efecto', '5/2', c, True)[0], 0)
    def test_simple(self):
        from model import circuit_direction
        c = {'Fuente':'P', 'Cámara posterior':'A', 'Escape / depósito':'R'}
        self.assertEqual(circuit_direction('Simple efecto', '3/2', c, True)[0], 1)
        self.assertEqual(circuit_direction('Simple efecto', '3/2', c, False)[0], -1)

class ControlTests(unittest.TestCase):
    def test_regulation(self):
        from model import effective_flow
        self.assertEqual(effective_flow(10, 'Regulador de caudal', 25), 2.5)
        self.assertEqual(effective_flow(10, 'Regulador unidireccional', 0), 0)
        with self.assertRaises(ValueError): effective_flow(10, 'Regulador de caudal', 101)
    def test_logic(self):
        from model import logic_signal
        for a in (False, True):
            for b in (False, True):
                self.assertEqual(logic_signal('Y (simultaneidad)', a, b), a and b)
                self.assertEqual(logic_signal('O (selectora)', a, b), a or b)
