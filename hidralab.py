#!/usr/bin/env python3
"""HidraLab: laboratorio didáctico de neumática e hidráulica."""
import json
import math
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from editor import CircuitEditor
from fisica import PhysicsWindow
from apariencia import aplicar_tema
from selectividad import SelectividadWindow
from model import PRESETS, calculate, validate, VALVES, circuit_direction, effective_flow, logic_signal

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        aplicar_tema(self)
        self.title('HidraLab · Neumática e hidráulica')
        self.geometry('1200x780'); self.minsize(900, 650)
        self.vars = {k: tk.StringVar(value=str(v)) for k, v in next(iter(PRESETS.values())).items()}
        self.preset = tk.StringVar(value=next(iter(PRESETS)))
        self.position = 0.0; self.direction = 0; self.running = False; self.last = None
        self.valve = tk.StringVar(value='3/2'); self.actuated = False
        self.actuator = tk.StringVar(value='Pulsador'); self.return_actuator = tk.StringVar(value='Muelle'); self.regulator = tk.StringVar(value='Sin regulador'); self.opening = tk.StringVar(value='100'); self.logic = tk.StringVar(value='Sin lógica'); self.input_a = tk.BooleanVar(value=False); self.input_b = tk.BooleanVar(value=False); self.symbol_x = 125; self.drag_x = None
        self.connections = {name: tk.StringVar(value='—') for name in ('Fuente', 'Cámara posterior', 'Cámara del vástago', 'Escape / depósito', 'Segundo escape')}
        self.build(); self.update_results(); self.editor.example(); self.editor.apply_checked(); self.state.set('Montaje listo: mantén pulsado Accionar para iniciar.'); self.after(40, self.tick)

    def build(self):
        header = tk.Frame(self, bg='#252931', padx=18, pady=3); header.pack(fill='x')
        logo_path = Path(__file__).resolve().parent / 'recursos' / 'logo-instituto.png'
        if logo_path.is_file():
            self.logo_instituto = tk.PhotoImage(file=str(logo_path)).subsample(3, 3)
            tk.Label(header, image=self.logo_instituto, bg='#252931', borderwidth=0).pack(side='left', padx=(0, 10))
        tk.Label(header, text='HIDRALAB', bg='#252931', fg='#e3e7ed', font=('Arial', 20, 'bold')).pack(side='left')
        tk.Label(header, text='  Laboratorio virtual de neumática e hidráulica', bg='#252931', fg='#9ba8ba', font=('Arial', 11)).pack(side='left')
        bar = tk.Frame(self, bg='#252931', padx=8, pady=4); bar.pack(fill='x')
        def grupo(title):
            frame = tk.LabelFrame(bar, text=title, bg='#35465e', fg='#bdcee3', font=('Arial', 9), padx=3, pady=2, highlightthickness=0, bd=1)
            frame.pack(side='left', padx=(0, 6), anchor='n')
            return frame
        general = grupo('Generales')
        # Iconos dibujados en Tk para que el lanzador no necesite imágenes externas.
        self.tool_icons = []
        tools = [('Nuevo montaje', self.load_preset, 'new', '#9bc4ed'), ('Abrir', self.open_file, 'open', '#e7bf78'), ('Guardar', self.save_file, 'save', '#85cda5'), ('Física de fluidos', lambda: PhysicsWindow(self), 'physics', '#82ced1')]
        for name, cmd, icon, color in tools:
            image = self.tool_icon(icon, color); self.tool_icons.append(image)
            ttk.Button(general, text=name, image=image, compound='top', style='Simulacion.TButton', command=cmd).pack(side='left', padx=1)
        learning = grupo('Guía y prácticas')
        for name, cmd, icon, color in [('Guía', self.guide, 'guide', '#c4ace8'), ('Selectividad', lambda: SelectividadWindow(self), 'example', '#e7bf78')]:
            image = self.tool_icon(icon, color); self.tool_icons.append(image)
            ttk.Button(learning, text=name, image=image, compound='top', style='Simulacion.TButton', command=cmd).pack(side='left', padx=1)
        drawing = grupo('Dibujo')
        self.mode_buttons = {}
        for name, cmd, icon, color in [
            ('Mover', lambda: self.editor.set_mode('move'), 'move', '#9bc4ed'),
            ('Conectar', lambda: self.editor.set_mode('wire'), 'connect', '#82ced1'),
            ('Deshacer', lambda: self.editor.undo(), 'reset', '#c4ace8'),
            ('Borrar selección', lambda: self.editor.delete(), 'delete', '#e69b9b'),
            ('Montaje de ejemplo', lambda: self.editor.example(), 'example', '#e7bf78'),
            ('Usar montaje', lambda: self.editor.apply(), 'use', '#85d6a4'),
        ]:
            image = self.tool_icon(icon, color); self.tool_icons.append(image)
            button = ttk.Button(drawing, text=name, image=image, compound='top', style='Simulacion.TButton', command=cmd); button.pack(side='left', padx=1)
            if name in ('Mover', 'Conectar'): self.mode_buttons['move' if name=='Mover' else 'wire'] = button
        simulation = grupo('Acción')
        image = self.tool_icon('run', '#85d6a4'); self.tool_icons.append(image)
        self.actuation_button = ttk.Button(simulation, text='Mantener pulsado', image=image, compound='top', style='Simulacion.TButton')
        self.actuation_button.pack(side='left')
        self.actuation_button.bind('<ButtonPress-1>', self.press_actuator)
        self.actuation_button.bind('<ButtonRelease-1>', self.release_actuator)
        self.actuation_button.bind('<KeyPress-space>', self.press_actuator)
        self.actuation_button.bind('<KeyRelease-space>', self.release_actuator)
        for label, cmd, icon, color in [('Retorno', self.activate_return, 'return', '#82ced1'), ('Pausar', self.pause, 'pause', '#e7bf78'), ('Reiniciar', self.reset, 'reset', '#c4ace8')]:
            image = self.tool_icon(icon, color); self.tool_icons.append(image)
            ttk.Button(simulation, text=label, image=image, compound='top', style='Simulacion.TButton', command=cmd).pack(side='left')
        preset_bar = ttk.Frame(self, padding=(10, 5)); preset_bar.pack(fill='x')
        ttk.Label(preset_bar, text='Montajes y prácticas:').pack(side='left')
        combo = ttk.Combobox(preset_bar, textvariable=self.preset, values=list(PRESETS), state='readonly', width=40); combo.pack(side='left', padx=6); combo.bind('<<ComboboxSelected>>', lambda e: self.load_preset())
        ttk.Button(preset_bar, text='Ejemplos guiados Y / O', command=lambda: self.editor.logic_example()).pack(side='left', padx=4)
        ttk.Button(preset_bar, text='Secuencias de selectividad', command=lambda: self.editor.sequence_example()).pack(side='left', padx=4)
        body = ttk.Panedwindow(self, orient='horizontal'); body.pack(fill='both', expand=True, padx=10, pady=(0, 10))
        sidebar = ttk.Frame(body); right = ttk.Frame(body, padding=(8, 0, 8, 8)); body.add(sidebar, weight=1); body.add(right, weight=3)
        sidebar_canvas = tk.Canvas(sidebar, bg='#292c32', highlightthickness=0, width=300)
        sidebar_scroll = ttk.Scrollbar(sidebar, orient='vertical', command=sidebar_canvas.yview)
        sidebar_canvas.configure(yscrollcommand=sidebar_scroll.set); sidebar_scroll.pack(side='right', fill='y'); sidebar_canvas.pack(side='left', fill='both', expand=True)
        left = ttk.Frame(sidebar_canvas, padding=(12, 4, 12, 12)); sidebar_window = sidebar_canvas.create_window(0, 0, anchor='nw', window=left)
        left.bind('<Configure>', lambda e: sidebar_canvas.configure(scrollregion=sidebar_canvas.bbox('all')))
        sidebar_canvas.bind('<Configure>', lambda e: sidebar_canvas.itemconfigure(sidebar_window, width=e.width))
        def scroll_sidebar(event):
            sidebar_canvas.yview_scroll(-1 if event.num==4 or event.delta>0 else 1, 'units')
        def bind_scroll(event):
            sidebar_canvas.bind_all('<MouseWheel>', scroll_sidebar); sidebar_canvas.bind_all('<Button-4>', scroll_sidebar); sidebar_canvas.bind_all('<Button-5>', scroll_sidebar)
        def unbind_scroll(event):
            sidebar_canvas.unbind_all('<MouseWheel>'); sidebar_canvas.unbind_all('<Button-4>'); sidebar_canvas.unbind_all('<Button-5>')
        sidebar.bind('<Enter>', bind_scroll); sidebar.bind('<Leave>', unbind_scroll)
        ttk.Label(left, text='Parámetros del circuito', font=('Arial', 13, 'bold')).pack(anchor='w', pady=(0, 8))
        ttk.Button(left, text='Parámetros del cilindro seleccionado', command=lambda: self.editor.cylinder_parameters()).pack(fill='x', pady=(0, 5))
        fields = [('Fluido', 'medium', ('Aire', 'Aceite')), ('Cilindro', 'kind', ('Simple efecto', 'Doble efecto')), ('Presión de alimentación (bar)', 'pressure', None), ('Diámetro del pistón (mm)', 'diameter', None), ('Diámetro del vástago (mm)', 'rod', None), ('Carrera (mm)', 'stroke', None), ('Caudal al cilindro (L/min)', 'flow', None), ('Carga resistente (N)', 'load', None)]
        for label, key, options in fields:
            ttk.Label(left, text=label).pack(anchor='w', pady=(7, 0))
            widget = ttk.Combobox(left, textvariable=self.vars[key], values=options, state='readonly') if options else ttk.Entry(left, textvariable=self.vars[key])
            widget.pack(fill='x'); widget.bind('<<ComboboxSelected>>' if options else '<Return>', lambda e: self.update_results())
        ttk.Button(left, text='Aplicar y calcular', command=self.update_results).pack(fill='x', pady=12)
        self.status = tk.StringVar(); ttk.Label(left, textvariable=self.status, wraplength=250, foreground='#e69b9b').pack(anchor='w')
        self.circuit_status = tk.StringVar(value='')
        self.logic_status = tk.StringVar(value='Sin válvula lógica')
        self.editor = CircuitEditor(self, right, left)
        conditions = ttk.Frame(left, padding=(0, 10)); conditions.pack(fill='x')
        ttk.Label(conditions, text='Condiciones de simulación', font=('Arial', 12, 'bold')).pack(anchor='w', pady=(0, 6))
        regulator = ttk.Frame(conditions); regulator.pack(fill='x')
        ttk.Label(regulator, text='Apertura del regulador (%):').pack(side='left')
        opening = ttk.Entry(regulator, textvariable=self.opening, width=6); opening.pack(side='left', padx=6); opening.bind('<Return>', lambda e: self.update_results())
        ttk.Button(regulator, text='Aplicar', command=self.update_results).pack(side='left')
        signals = ttk.Frame(conditions); signals.pack(fill='x', pady=(8, 2))
        self.signal_buttons = {}
        for label, variable in (('A', self.input_a), ('B', self.input_b)):
            button = ttk.Button(signals, command=lambda v=variable: self.toggle_signal(v), style='Senal.TButton')
            button.pack(side='left', padx=(0, 8)); self.signal_buttons[label] = (button, variable)
            variable.trace_add('write', lambda *_: self.refresh_signal_buttons())
        self.refresh_signal_buttons()
        ttk.Label(conditions, textvariable=self.logic_status).pack(anchor='w')
        self.update_mode_buttons('move')
        panel = ttk.Frame(right, padding=(4, 6)); panel.pack(side='bottom', fill='x')
        ttk.Label(panel, text='Mensajes y resultados', font=('Arial', 11, 'bold')).pack(anchor='w')
        ttk.Label(panel, textvariable=self.editor.notice, wraplength=1100).pack(anchor='w')
        self.state = tk.StringVar(); ttk.Label(panel, textvariable=self.state).pack(anchor='w')
        self.results = tk.Text(panel, height=7, wrap='word', font=('Arial', 10), relief='flat', bg='#222730', fg='#e1e8f1', padx=10, pady=8); self.results.pack(fill='x', pady=(4, 0))
        ttk.Label(panel, text='Modelo ideal: caudal constante, sin fugas ni rozamiento. No representa transitorios ni dimensiona equipos reales.', foreground='#9ba8ba', wraplength=700).pack(anchor='w')
        self.editor.pack(fill='both', expand=True)

    def update_mode_buttons(self, mode):
        for name, button in self.mode_buttons.items():
            button.configure(style='ModoActivo.TButton' if name==mode else 'Simulacion.TButton')

    def refresh_signal_buttons(self):
        for name, (button, variable) in self.signal_buttons.items():
            active = variable.get()
            button.configure(text=f'Señal {name}: '+('ACTIVA' if active else 'inactiva'), style='SenalActiva.TButton' if active else 'Senal.TButton')

    def toggle_signal(self, variable):
        variable.set(not variable.get()); self.logic_changed()

    def tool_icon(self, kind, color):
        """Pequeños iconos de línea, como los de la barra de TajoLab."""
        image = tk.PhotoImage(width=24, height=24)
        def line(x1, y1, x2, y2):
            dx, dy = x2-x1, y2-y1
            steps = max(abs(dx), abs(dy), 1)
            for i in range(steps+1):
                x, y = round(x1+dx*i/steps), round(y1+dy*i/steps)
                image.put(color, to=(x, y, min(x+2, 24), min(y+2, 24)))
        shapes = {
            'new': [(6,2,18,2),(18,2,18,21),(18,21,6,21),(6,21,6,2),(9,8,15,8),(9,12,15,12),(9,16,14,16)],
            'open': [(2,7,9,7),(9,7,11,9),(11,9,21,9),(21,9,18,19),(18,19,3,19),(3,19,2,7)],
            'save': [(4,2,19,2),(19,2,20,4),(20,4,20,21),(20,21,4,21),(4,21,4,2),(8,2,8,9),(8,9,16,9),(16,9,16,2),(8,21,8,14),(8,14,16,14),(16,14,16,21)],
            'physics': [(7,2,16,2),(10,2,10,9),(14,2,14,9),(10,9,4,19),(4,19,6,21),(6,21,18,21),(18,21,20,19),(20,19,14,9),(7,16,17,16)],
            'guide': [(3,4,10,4),(10,4,12,6),(12,6,14,4),(14,4,21,4),(21,4,21,19),(21,19,14,19),(14,19,12,21),(12,21,10,19),(10,19,3,19),(3,19,3,4),(12,6,12,21)],
            'add': [(12,3,12,20),(3,12,20,12)],
            'move': [(12,2,12,21),(2,12,21,12),(12,2,9,5),(12,2,15,5),(12,21,9,18),(12,21,15,18),(2,12,5,9),(2,12,5,15),(21,12,18,9),(21,12,18,15)],
            'connect': [(3,5,8,5),(8,5,8,10),(8,10,3,10),(3,10,3,5),(15,14,20,14),(20,14,20,19),(20,19,15,19),(15,19,15,14),(8,8,12,8),(12,8,12,16),(12,16,15,16)],
            'delete': [(5,6,19,6),(9,3,15,3),(7,6,8,20),(8,20,17,20),(17,20,18,6),(11,9,11,17),(14,9,14,17)],
            'example': [(3,4,20,4),(20,4,20,20),(20,20,3,20),(3,20,3,4),(7,8,16,8),(7,12,16,12),(7,16,13,16)],
            'use': [(3,12,9,18),(9,18,20,5)],
            'run': [(6,3,6,20),(6,3,19,12),(19,12,6,20)],
            'return': [(18,4,18,17),(18,17,5,17),(5,17,10,12),(5,17,10,21)],
            'pause': [(8,4,8,19),(15,4,15,19)],
            'reset': [(5,10,5,6),(5,6,9,6),(5,6,8,3),(8,3,16,3),(16,3,20,7),(20,7,20,16),(20,16,16,20),(16,20,8,20),(8,20,5,17)]}
        for segment in shapes[kind]: line(*segment)
        return image

    def params(self):
        p = {k: v.get() for k, v in self.vars.items()}
        for k in ('pressure', 'diameter', 'rod', 'stroke', 'flow', 'load'):
            try: p[k] = float(p[k].replace(',', '.'))
            except ValueError: raise ValueError('Introduce un número válido en todos los campos.')
        validate(p); return p

    def update_results(self):
        try:
            p = self.params(); opening = float(self.opening.get().replace(',', '.')); flow = effective_flow(p['flow'], self.regulator.get(), opening)
            # Calculate unrestricted values if closed, but display that no motion is possible.
            calc_p = dict(p, flow=flow if flow > 0 else p['flow']); r = calculate(calc_p)
        except ValueError as e: self.status.set(str(e)); self.running = False; return False
        self.status.set(''); self.p = p; self.r = r; self.effective_flow = flow
        if self.running: self.running = False; self.state.set('Datos aplicados: vuelve a accionar')
        text = (f"Caudal regulado de avance: {flow:g} L/min  |  apertura: {opening:g} %\n"
                f"Área del pistón: {r['area']*1e4:.2f} cm²    ·    Área anular: {r['annular']*1e4:.2f} cm²\n"
                f"Avance: fuerza ideal {r['force_out']:.0f} N  |  velocidad {r['speed_out']*1000:.1f} mm/s  |  tiempo {r['time_out']:.2f} s\n")
        if flow == 0: text += 'Regulador cerrado: avance detenido; tiempos anteriores sin regulación.\n'
        if p['kind'] == 'Doble efecto':
            back = calculate(p) if self.regulator.get() == 'Regulador unidireccional' else r
            if flow == 0 and self.regulator.get() == 'Regulador de caudal': text += 'Retroceso detenido por el regulador cerrado.\n'
            else: text += f"Retroceso: fuerza ideal {back['force_in']:.0f} N  |  velocidad {back['speed_in']*1000:.1f} mm/s  |  tiempo {back['time_in']:.2f} s\n"
        else: text += 'Retroceso por muelle: velocidad y fuerza no calculadas.\n'
        text += f"Presión mínima ideal para la carga en avance: {r['required_pressure']:.2f} bar\n"
        text += ('La fuerza de avance supera la carga.' if r['force_out'] > p['load'] else 'La fuerza de avance no supera la carga: el cilindro no avanza en este modelo.')
        self.results.configure(state='normal'); self.results.delete('1.0', 'end'); self.results.insert('1.0', text); self.results.configure(state='disabled'); self.draw(); return True

    def draw(self):
        if hasattr(self, 'editor'): self.editor.draw()

    def logic_changed(self):
        circuit=self.editor.logic_circuit if self.editor.valid else None
        if circuit:
            circuit.a=self.input_a.get(); circuit.b=self.input_b.get()
            self.logic_status.set(f'{circuit.kind}: salida {int(circuit.active)}')
            self.running=True; self.last=None; return
        active = logic_signal(self.logic.get(), self.input_a.get(), self.input_b.get())
        self.logic_status.set('Salida: ' + ('1' if active else '0') if self.logic.get() != 'Sin lógica' else 'Sin válvula lógica')
        if self.logic.get() != 'Sin lógica': self.operate(active)

    def drag_start(self, event):
        y = max(self.canvas.winfo_height(), 280)*0.52+75
        vx = max(100, min(self.symbol_x, max(self.canvas.winfo_width(), 500)-170))
        if vx <= event.x <= vx+100 and y-20 <= event.y <= y+20: self.drag_x = event.x-vx

    def drag_move(self, event):
        if self.drag_x is not None:
            self.symbol_x = event.x-self.drag_x; self.draw()

    def change_actuator(self):
        self.running = False; self.actuated = False; self.check_circuit()
        self.state.set('Accionamiento seleccionado; pulsa Accionar')

    def check_circuit(self):
        self.running = False
        direction, message = circuit_direction(self.vars['kind'].get(), self.valve.get(), {k: v.get() for k,v in self.connections.items()}, self.actuated)
        self.circuit_status.set(message)
        self.draw()
        return direction

    def connect_example(self):
        double = self.vars['kind'].get() == 'Doble efecto'
        self.valve.set('5/2' if double else '3/2')
        values = {'Fuente':'P', 'Cámara posterior':'A', 'Cámara del vástago':'B' if double else '—', 'Escape / depósito':'R', 'Segundo escape':'S' if double else '—'}
        for key, value in values.items(): self.connections[key].set(value)
        self.check_circuit()

    def operate(self, actuated):
        if not self.editor.valid:
            self.state.set('Pulsa Usar montaje para comprobar el circuito'); return
        if not self.update_results(): return
        if not actuated and self.return_actuator.get() != 'Muelle' and self.logic.get() == 'Sin lógica':
            self.state.set('Biestable: usa Invertir para cambiar de posición'); return
        self.actuated = actuated
        direction = self.check_circuit()
        if direction:
            self.direction = direction; self.running = True; self.last = None
        else: self.state.set('Circuito incompleto: revisa las conexiones')

    def press_actuator(self, event=None):
        if getattr(getattr(self, 'editor', None), 'logic_circuit', None) and self.editor.valid:
            self.state.set('Usa los botones Señal A y Señal B en Condiciones de simulación.'); return 'break'
        if getattr(getattr(self, 'editor', None), 'multi', None) and self.editor.valid:
            self.editor.multi.press(); self.running=True; self.last=None; return 'break'
        if getattr(getattr(self, 'editor', None), 'sequence', None):
            self.editor.sequence.start(); self.running=True; self.last=None; self.state.set('Secuencia en marcha'); return 'break'
        if self.logic.get() != 'Sin lógica':
            self.state.set('La válvula está gobernada por las señales A y B'); return 'break'
        self.operate(True)
        return 'break'

    def release_actuator(self, event=None):
        if getattr(getattr(self, 'editor', None), 'logic_circuit', None) and self.editor.valid: return 'break'
        if getattr(getattr(self, 'editor', None), 'multi', None) and self.editor.valid:
            self.editor.multi.release(); return 'break'
        if getattr(getattr(self, 'editor', None), 'sequence', None): return 'break'
        if self.logic.get() == 'Sin lógica' and self.return_actuator.get() == 'Muelle' and self.actuated:
            self.operate(False)
        return 'break'

    def activate_return(self):
        if getattr(self.editor, 'multi', None) and self.editor.valid:
            for ci in self.editor.multi.directions: self.editor.multi.directions[ci]=-1
            self.running=True; self.last=None; return
        if not self.editor.valid:
            self.state.set('Pulsa Usar montaje para comprobar el circuito'); return
        if self.logic.get() != 'Sin lógica':
            self.state.set('La válvula está gobernada por las señales A y B'); return
        if self.return_actuator.get() == 'Muelle':
            self.state.set('El muelle retorna automáticamente al soltar'); return
        if not self.update_results(): return
        self.actuated = False
        direction = self.check_circuit()
        if direction: self.direction = direction; self.running = True; self.last = None

    def start(self):
        if self.update_results(): self.running=True; self.last=None
    def pause(self): self.running=False; self.last=None; self.state.set('Pausado')
    def set_direction(self, direction):
        self.operate(direction == 1)
    def reset(self):
        self.running=False; self.direction=0; self.position=0; self.last=None
        if self.editor.sequence: self.editor.sequence.reset()
        if self.editor.multi: self.editor.multi.reset()
        if self.editor.logic_circuit:
            self.editor.logic_circuit.position=0; self.editor.logic_circuit.a=False; self.editor.logic_circuit.b=False
            self.input_a.set(False); self.input_b.set(False); self.logic_status.set(f'{self.editor.logic_circuit.kind}: salida 0')
        self.state.set('En reposo'); self.draw()
    def tick(self):
        import time
        now=time.monotonic()
        if self.editor.logic_circuit and self.editor.valid:
            circuit=self.editor.logic_circuit
            if self.running:
                dt=min(now-self.last,0.1) if self.last is not None else 0
                if circuit.active and (self.effective_flow<=0 or self.r['force_out']<=self.p['load']):
                    self.running=False; self.state.set('Sin caudal o carga excesiva')
                else:
                    circuit.step(dt,self.r['time_out']); self.state.set('Avanzando' if circuit.active else 'Retorno por muelle (animación)'); self.draw()
                    if (circuit.active and circuit.position>=1) or (not circuit.active and circuit.position<=0): self.running=False
            self.last=now if self.running else None; self.after(40,self.tick); return
        if self.editor.multi and self.editor.valid:
            if self.running:
                dt=min(now-self.last,0.1) if self.last is not None else 0
                if self.effective_flow<=0:
                    self.running=False; self.state.set('Sin caudal')
                else:
                    times_out={}; times_in={}
                    for ci in self.editor.multi.pairs:
                        node=self.editor.nodes[ci]; params=dict(self.p,**node.get('parameters',{})); params['kind']='Doble efecto' if node['kind']=='Cilindro doble' else 'Simple efecto'; params['flow']=self.effective_flow
                        validate(params); result=calculate(params)
                        times_out[ci]=result['time_out'] if result['force_out']>params['load'] else float('inf')
                        times_in[ci]=result['time_in'] if params['kind']=='Doble efecto' else 2.0
                    self.editor.multi.step(dt,times_out,times_in)
                    self.state.set('Simulación de varios cilindros')
                    self.draw()
            self.last=now if self.running else None; self.after(40,self.tick); return
        if self.editor.sequence:
            if self.running:
                dt=min(now-self.last, 0.1) if self.last is not None else 0
                self.editor.sequence.step(dt/2)
                self.state.set(f'{self.editor.sequence.phase} · ciclos: {self.editor.sequence.cycles}')
                if self.editor.sequence.phase=='espera': self.running=False
                self.draw()
            self.last=now if self.running else None; self.after(40,self.tick); return
        if self.running and not self.editor.valid:
            self.running=False; self.state.set('Circuito modificado: pulsa Usar montaje')
        if self.running and self.direction and hasattr(self,'p'):
            dt=min(now-self.last, 0.1) if self.last is not None else 0
            if self.direction == 1 and self.effective_flow <= 0:
                self.state.set('Regulador cerrado: sin caudal'); self.running=False
            elif self.direction == 1 and self.r['force_out'] <= self.p['load']:
                self.state.set('Carga excesiva'); self.running=False
            else:
                # Spring return is an illustrative fixed duration, not a calculated physical result.
                duration=self.r['time_out'] if self.direction==1 else ((calculate(self.p)['time_in'] if self.regulator.get() == 'Regulador unidireccional' or self.effective_flow == 0 else self.r['time_in']) if self.p['kind']=='Doble efecto' else 2.0)
                if self.direction == -1 and self.regulator.get() == 'Regulador de caudal' and self.effective_flow == 0:
                    self.running=False; self.state.set('Regulador cerrado: sin caudal'); self.last=None; self.after(40,self.tick); return
                self.position=max(0, min(1, self.position+self.direction*dt/duration)); self.state.set('Avanzando' if self.direction==1 else ('Retorno por muelle (animación)' if self.p['kind']=='Simple efecto' else 'Retrocediendo'))
                if (self.direction > 0 and self.position >= 1) or (self.direction < 0 and self.position <= 0):
                    if self.direction > 0 and self.editor.limit_return is not None:
                        self.actuated=False; self.direction=-1; self.state.set('Final de carrera activado: retorno automático')
                    else:
                        self.running=False; self.state.set('Fin de carrera')
                self.draw()
        self.last=now if self.running else None; self.after(40,self.tick)
    def load_preset(self):
        self.reset()
        for k,v in PRESETS[self.preset.get()].items(): self.vars[k].set(str(v))
        self.update_results(); self.editor.example(self.vars['kind'].get() == 'Doble efecto'); self.editor.apply_checked()
    def save_file(self):
        try: p=self.params()
        except ValueError as e: messagebox.showerror('Datos incorrectos', str(e)); return
        path=filedialog.asksaveasfilename(defaultextension='.hidralab.json', filetypes=[('Proyecto HidraLab','*.hidralab.json'),('JSON','*.json')])
        if path:
            try:
                with open(path,'w',encoding='utf-8') as f: json.dump({'version':6,'drawing':self.editor.export_drawing(),'return_actuator':self.return_actuator.get(),'parameters':p,'regulator':self.regulator.get(),'opening':self.opening.get(),'logic':self.logic.get(),'actuator':self.actuator.get(),'symbol_x':self.symbol_x,'valve':self.valve.get(),'connections':{k:v.get() for k,v in self.connections.items()}},f,ensure_ascii=False,indent=2)
            except OSError as e: messagebox.showerror('Error al guardar',str(e))
    def open_file(self):
        path=filedialog.askopenfilename(filetypes=[('Proyecto HidraLab','*.json'),('Todos los archivos','*')])
        if not path: return
        try:
            with open(path,encoding='utf-8') as f: data=json.load(f)
            if data.get('version') not in (1, 2, 3, 4, 5, 6): raise ValueError('Versión de proyecto no admitida.')
            p=data['parameters']; validate(p)
            for k in self.vars:
                if k not in p: raise ValueError('Faltan parámetros en el proyecto.')
            self.reset()
            for k,v in p.items():
                if k in self.vars: self.vars[k].set(str(v))
            if data['version'] in (2, 3, 4, 5, 6):
                valve = data.get('valve'); connections = data.get('connections')
                if valve not in VALVES or not isinstance(connections, dict) or any(connections.get(k) not in ('—', 'P', 'A', 'B', 'R', 'S') for k in self.connections): raise ValueError('Conexiones de válvula incorrectas.')
                actuator = data.get('actuator', 'Pulsador')
                legacy = {'Pulsador con muelle': ('Pulsador', 'Muelle'), 'Palanca con muelle': ('Palanca', 'Muelle'), 'Electroválvula con muelle': ('Solenoide', 'Muelle'), 'Palanca biestable': ('Palanca', 'Palanca'), 'Doble solenoide biestable': ('Solenoide', 'Solenoide')}
                actuator, return_act = legacy.get(actuator, (actuator, data.get('return_actuator', 'Muelle')))
                if actuator not in ('Pulsador', 'Palanca', 'Solenoide', 'Pilotaje neumático', 'Rodillo') or return_act not in ('Muelle', 'Pulsador', 'Palanca', 'Solenoide', 'Pilotaje neumático', 'Rodillo'): raise ValueError('Accionamiento o retorno desconocido.')
                self.actuator.set(actuator); self.return_actuator.set(return_act)
                self.symbol_x = float(data.get('symbol_x', 125))
                if not math.isfinite(self.symbol_x): raise ValueError('Posición inválida.')
                regulator = data.get('regulator', 'Sin regulador'); opening = str(data.get('opening', '100')); logic = data.get('logic', 'Sin lógica')
                effective_flow(p['flow'], regulator, float(opening)); logic_signal(logic, False, False)
                self.regulator.set(regulator); self.opening.set(opening); self.logic.set(logic); self.input_a.set(False); self.input_b.set(False)
                self.valve.set(valve)
                for k, v in self.connections.items(): v.set(connections[k])
                self.check_circuit()
            else: self.connect_example()
            if data['version']==6:
                self.editor.import_drawing(data['drawing']); self.editor.notice.set('Proyecto abierto. Pulsa Usar montaje para comprobar el circuito.')
            else:
                self.editor.valid = False; self.editor.notice.set('Proyecto antiguo abierto: reconstruye el dibujo y pulsa Usar montaje.')
            self.update_results()
        except (OSError,ValueError,TypeError,KeyError,json.JSONDecodeError) as e: messagebox.showerror('No se pudo abrir el proyecto',str(e))
    def guide(self):
        win=tk.Toplevel(self); win.title('Guía y prácticas'); win.geometry('750x600')
        t=tk.Text(win,wrap='word',padx=20,pady=15); t.pack(fill='both',expand=True)
        t.insert('1.0', GUIDE); t.configure(state='disabled')

GUIDE = '''HIDRALAB · GUÍA Y PRÁCTICAS

Selecciona un montaje, modifica sus parámetros y pulsa Aplicar y calcular. Selecciona una válvula y conecta sus puertos mediante las listas. Para empezar pulsa Conectar ejemplo. Mantén pulsado Accionar para avanzar; al soltar, el muelle devuelve la válvula automáticamente; Pausar y Reiniciar controlan la animación. P es alimentación, A y B son conexiones al cilindro y R y S escapes o retornos al depósito. La 3/2 controla el simple efecto; las 4/2 y 5/2, el doble efecto. Si las conexiones son incorrectas el cilindro no se mueve. Selecciona pulsador, palanca o electroválvula con muelle: Accionar conmuta y Soltar vuelve a reposo. Si el retorno es un segundo accionamiento, la posición permanece al soltar; pulsa Accionar retorno para cambiarla. Arrastra horizontalmente el símbolo de la válvula en el dibujo. Guarda los parámetros para recuperarlos después.

REGULACIÓN Y LÓGICA
Selecciona un regulador y escribe la apertura en %. El caudal efectivo se aproxima como caudal indicado × apertura/100. El unidireccional regula el avance y deja libre el retorno; el bidireccional regula ambos sentidos. Para Y u O activa las casillas A y B: la salida pilota directamente la válvula principal (Y exige las dos señales; O requiere una). Es un modelo ideal, sin pérdidas ni simulación de red de mando. La lógica debe usarse con accionamiento con muelle.

FUNDAMENTOS
Presión: p = F / A. En unidades SI, 1 bar = 100 000 Pa. Área del pistón: A = πD²/4. En retroceso de doble efecto se resta el área del vástago. Caudal: Q = A·v; tiempo de recorrido: t = carrera/v. Convierte mm a m y L/min a m³/s antes de operar.

PRÁCTICA 1 · 4.º ESO: fuerza y presión
Elige el cilindro neumático de doble efecto. Con 6 bar y 40 mm de diámetro, calcula la fuerza de avance. Cambia a 3 bar y compara. ¿Qué ocurre si duplicas el diámetro? Comprueba tus resultados en el laboratorio.

PRÁCTICA 2 · 4.º ESO: carga y movimiento
Con el montaje anterior aumenta la carga hasta que el cilindro deje de avanzar. Calcula la presión mínima y explica qué sucede en el límite de fuerza. En este modelo se necesita fuerza estrictamente mayor que la carga.

PRÁCTICA 3 · 2.º Bachillerato: avance y retroceso
Ajusta el caudal a 60 L/min. Para un pistón de 40 mm y vástago de 16 mm a 6 bar, calcula ambas áreas, fuerzas, velocidades y tiempos para 100 mm de carrera. ¿Por qué difieren avance y retroceso?

PRÁCTICA 4 · 2.º Bachillerato: prensa hidráulica
Selecciona la prensa. Calcula la fuerza ideal y la presión mínima para 10 000 N. ¿Qué diámetro mínimo necesitarías para esa carga a 50 bar? Contrasta tu propuesta cambiando los datos.

ALCANCE DEL MODELO
Las fuerzas y tiempos son ideales. No se modelan compresibilidad del aire, pérdidas de carga, rendimiento, fricción, presión de retorno ni dinámica de la carga. El caudal introducido es el caudal efectivo en el cilindro, no el caudal normalizado de un compresor. En simple efecto, el retorno por muelle es solo una animación de 2 s y no se calcula la fuerza del muelle. La carga solo se comprueba durante el avance. El montaje admite un cilindro y una válvula direccional; no simula redes generales ni un diseño para instalaciones reales.
'''

if __name__ == '__main__': App().mainloop()
