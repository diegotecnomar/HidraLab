import unittest
from circuito_logico import CircuitoLogico

class CircuitoLogicoTests(unittest.TestCase):
    def setUp(self):
        self.nodes={0:{'kind':'Fuente'},1:{'kind':'Escape / depósito'},2:{'kind':'Cilindro simple'},3:{'kind':'Válvula O'},4:{'kind':'Válvula 3/2','act':'Pulsador','return':'Muelle'},5:{'kind':'Válvula 3/2','act':'Pulsador','return':'Muelle'}}
        self.wires=[((3,'out'),(2,'A')),((4,'A'),(3,'A')),((5,'A'),(3,'B')),((4,'P'),(0,'p')),((5,'P'),(0,'p')),((4,'R'),(1,'p')),((5,'R'),(1,'p'))]
    def test_tablas_y_movimiento(self):
        for kind in ('Válvula O','Válvula Y'):
            self.nodes[3]['kind']=kind
            c=CircuitoLogico(self.nodes,self.wires)
            for a,b in ((False,False),(False,True),(True,False),(True,True)):
                c.a,c.b=a,b
                self.assertEqual(c.active, (a or b) if kind=='Válvula O' else (a and b))
            c.step(1,1); self.assertEqual(c.position,1)
            c.a=c.b=False; c.step(2,1); self.assertEqual(c.position,0)
    def test_falta_escape(self):
        with self.assertRaises(ValueError): CircuitoLogico(self.nodes,self.wires[:-1])
