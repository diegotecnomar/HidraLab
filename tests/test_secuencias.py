import unittest
from secuencias import MODOS, Sequence

class SequenceTests(unittest.TestCase):
    def test_dos_cilindros(self):
        s = Sequence(MODOS[0]); s.start(); s.step(1)
        self.assertEqual((s.a, s.b, s.phase), (1, 0, 'avance B'))
        s.step(1); self.assertEqual(s.phase, 'retorno simultáneo')
        s.step(1); self.assertEqual((s.a, s.b, s.phase, s.cycles), (0, 0, 'espera', 1))
    def test_pulsador_espera(self):
        s = Sequence(MODOS[1]); s.start(); s.step(3)
        self.assertEqual((s.a, s.phase, s.cycles), (0, 'espera', 1))
        s.step(10); self.assertEqual(s.cycles, 1)
    def test_ciclo_continuo(self):
        s = Sequence(MODOS[2]); s.start(); s.step(4.5)
        self.assertEqual(s.cycles, 2)
        self.assertAlmostEqual(s.a, .5)
        s.reset(); self.assertEqual((s.phase,s.cycles), ('espera',0))
