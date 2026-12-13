import unittest
from types import SimpleNamespace
from editor import CircuitEditor

class DibujoTests(unittest.TestCase):
    def test_roundtrip(self):
        editor=SimpleNamespace(nodes={1:{'kind':'Fuente','x':100,'y':100},2:{'kind':'Cilindro simple','x':200,'y':200,'parameters':{'diameter':30}}},wires=[((1,'p'),(2,'A'))],wire_points={((1,'p'),(2,'A')):[(150,120)]},next_id=3)
        data=CircuitEditor.export_drawing(editor)
        editor.ports=lambda node: CircuitEditor.ports(editor,node)
        editor.remember=lambda: None; editor.draw=lambda: None
        CircuitEditor.import_drawing(editor,data)
        self.assertEqual(editor.wires,[((1,'p'),(2,'A'))])
        self.assertEqual(editor.wire_points[editor.wires[0]],[(150,120)])
        self.assertEqual(editor.nodes[2]['parameters']['diameter'],30)
