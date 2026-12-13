"""Simulador didáctico de secuencias neumáticas predefinidas."""
import time
import tkinter as tk
from tkinter import ttk

MODOS = ('Problema 2 · Dos cilindros', 'Problema 3 · Ciclo por pulsador', 'Problema 4 · Ciclo continuo')

class Sequence:
    def __init__(self, mode):
        self.mode = mode
        self.reset()
    def reset(self):
        self.a = self.b = 0.0
        self.phase = 'espera'
        self.cycles = 0
    def start(self):
        if self.phase == 'espera': self.phase = 'avance A'
    def step(self, dt):
        remaining = max(0.0, dt)
        while remaining and self.phase != 'espera':
            phase = self.phase
            pos = self.b if phase == 'avance B' else self.a
            distance = (1-pos) if phase.startswith('avance') else pos
            if phase == 'retorno simultáneo': distance = max(self.a, self.b)
            delta = min(remaining, distance)
            if phase == 'avance A': self.a += delta
            elif phase == 'avance B': self.b += delta
            elif phase == 'retorno simultáneo': self.a = max(0, self.a-delta); self.b = max(0, self.b-delta)
            else: self.a -= delta
            remaining -= delta
            if delta < distance: break
            if phase == 'avance A': self.phase = 'avance B' if self.mode == MODOS[0] else 'retorno A'
            elif phase == 'avance B': self.phase = 'retorno simultáneo'
            else:
                self.cycles += 1
                self.phase = 'avance A' if self.mode == MODOS[2] else 'espera'

class SequenceWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title('HidraLab · Secuencias neumáticas'); self.geometry('900x600'); self.minsize(700,500); self.configure(bg='#292c32')
        bar=ttk.Frame(self,padding=10); bar.pack(fill='x')
        ttk.Label(bar,text='Secuencia:').pack(side='left')
        self.mode=tk.StringVar(value=MODOS[0]); selector=ttk.Combobox(bar,textvariable=self.mode,values=MODOS,state='readonly',width=34); selector.pack(side='left',padx=8); selector.bind('<<ComboboxSelected>>',lambda e:self.reset())
        ttk.Button(bar,text='Iniciar / pulsador M',command=self.start).pack(side='left',padx=4)
        ttk.Button(bar,text='Pausar / continuar',command=self.pause).pack(side='left',padx=4)
        ttk.Button(bar,text='Reiniciar',command=self.reset).pack(side='left',padx=4)
        self.canvas=tk.Canvas(self,bg='#f4f5f7',highlightthickness=1,highlightbackground='#525e6f'); self.canvas.pack(fill='both',expand=True,padx=12,pady=8)
        self.canvas.bind('<Configure>',lambda e:self.draw())
        self.info=tk.StringVar(); ttk.Label(self,textvariable=self.info,wraplength=850,justify='left').pack(fill='x',padx=12,pady=8)
        self.model=Sequence(self.mode.get()); self.running=False; self.last=None; self.draw(); self.after(40,self.tick)
    def reset(self):
        self.model=Sequence(self.mode.get()); self.running=False; self.last=None; self.draw()
    def start(self):
        self.model.start(); self.running=True; self.last=time.monotonic(); self.draw()
    def pause(self):
        self.running=not self.running; self.last=time.monotonic(); self.draw()
    def tick(self):
        now=time.monotonic()
        if self.running and self.last is not None:
            self.model.step(min(now-self.last,0.1)/2)
            if self.model.phase=='espera': self.running=False
            self.draw()
        self.last=now; self.after(40,self.tick)
    def draw(self):
        if not hasattr(self,'model'): return
        c=self.canvas; c.delete('all'); w=max(c.winfo_width(),700)
        c.create_text(25,25,anchor='w',text='SIMULACIÓN DIDÁCTICA DE LA SECUENCIA',font=('Arial',14,'bold'),fill='#17364a')
        def cylinder(y,name,pos):
            x=120; length=min(260,w-340); piston=x+15+pos*(length-30)
            c.create_text(30,y,text=name,anchor='w',font=('Arial',15,'bold'),fill='#17364a')
            c.create_rectangle(x,y-22,x+length,y+22,outline='#17364a',width=3)
            c.create_line(piston,y-21,piston,y+21,fill='#17364a',width=4)
            c.create_line(piston,y,x+length+80+pos*50,y,fill='#17364a',width=5)
            c.create_text(x,y+47,anchor='w',text=f'Posición: {pos*100:.0f} %',fill='#176486',font=('Arial',11))
            c.create_text(x+length,y+47,text='Final de carrera' if pos>=1 else '',fill='#bf6425')
        cylinder(120,'A',self.model.a)
        if self.mode.get()==MODOS[0]: cylinder(260,'B',self.model.b)
        c.create_text(30,360,anchor='w',text=f'Estado: {self.model.phase}    ·    Ciclos completos: {self.model.cycles}',font=('Arial',12,'bold'),fill='#17364a')
        if self.mode.get()==MODOS[0]:
            desc='A avanza; su final activa B. Al llegar B al final, se ordena el retorno de ambos. Modelo temporal idealizado: la simultaneidad real depende del montaje y de los caudales.'
        elif self.mode.get()==MODOS[1]: desc='Cada pulsación de M inicia el avance; el final de carrera ordena el retorno. Al volver, espera una nueva pulsación.'
        else: desc='El cilindro alterna avance y retorno continuamente. El retorno por muelle y la duración son ilustrativos.'
        self.info.set(desc+' La animación es esquemática; no calcula pilotajes ni tiempos físicos.')
