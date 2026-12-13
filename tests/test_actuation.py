import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hidralab import App

class Var:
    def __init__(self, value): self.value = value
    def get(self): return self.value
    def set(self, value): self.value = value

class ActuationTests(unittest.TestCase):
    def test_press_and_release_spring(self):
        calls = []
        app = SimpleNamespace(logic=Var('Sin lógica'), return_actuator=Var('Muelle'), actuated=True, operate=calls.append, state=Var(''))
        App.press_actuator(app); App.release_actuator(app)
        self.assertEqual(calls, [True, False])
    def test_release_bistable_holds_position(self):
        calls = []
        app = SimpleNamespace(logic=Var('Sin lógica'), return_actuator=Var('Solenoide'), actuated=True, operate=calls.append, state=Var(''))
        App.press_actuator(app); App.release_actuator(app)
        self.assertEqual(calls, [True])
    def test_secondary_return(self):
        app = SimpleNamespace(editor=SimpleNamespace(valid=True), logic=Var('Sin lógica'), return_actuator=Var('Solenoide'), actuated=True, update_results=lambda: True, check_circuit=lambda: -1, state=Var(''))
        App.activate_return(app)
        self.assertFalse(app.actuated); self.assertEqual(app.direction, -1); self.assertTrue(app.running)
    def test_logic_owns_valve(self):
        calls=[]
        app=SimpleNamespace(logic=Var('Y (simultaneidad)'), state=Var(''), operate=calls.append)
        App.press_actuator(app)
        self.assertEqual(calls, [])

if __name__ == '__main__': unittest.main()
