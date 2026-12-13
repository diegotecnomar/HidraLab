import unittest
from multicircuito import MultiCircuit

class MultiTests(unittest.TestCase):
    def setUp(self):
        self.nodes={0:{'kind':'Fuente'},1:{'kind':'Cilindro doble'},2:{'kind':'Cilindro doble'},3:{'kind':'Válvula 4/2','act':'Pulsador','return':'Pilotaje neumático'},4:{'kind':'Válvula 4/2','act':'Pilotaje neumático','return':'Muelle'},5:{'kind':'Escape / depósito'},6:{'kind':'Final de carrera','cylinder':1}}
        self.wires=[((0,'p'),(3,'P')),((0,'p'),(4,'P')),((3,'A'),(1,'A')),((3,'B'),(1,'B')),((4,'A'),(2,'A')),((4,'B'),(2,'B')),((3,'R'),(5,'p')),((4,'R'),(5,'p')),((6,'salida'),(4,'pilot'))]
    def test_limit_starts_second_cylinder(self):
        m=MultiCircuit(self.nodes,self.wires); m.press(); m.step(1,1,1)
        self.assertEqual(m.positions[1],1); self.assertEqual(m.directions[2],1)
        m.step(.5,1,1); self.assertEqual(m.positions[2],.5)
    def test_missing_connection(self):
        with self.assertRaises(ValueError): MultiCircuit(self.nodes,self.wires[:-1])
    def test_return_signal(self):
        self.wires[-1]=((6,'salida'),(3,'retorno'))
        m=MultiCircuit(self.nodes,self.wires); m.press(); m.step(1,1,1); m.step(1,1,1)
        self.assertEqual(m.positions[1],0)
