"""Calculadoras didácticas de mecánica de fluidos y representación esquemática."""
import math
import tkinter as tk
from tkinter import ttk

RHO_G = 9.81

def number(value, name, positive=False, nonnegative=False):
    try: result = float(str(value).replace(',', '.'))
    except ValueError: raise ValueError(f'{name}: introduce un número válido.')
    if not math.isfinite(result) or (positive and result <= 0) or (nonnegative and result < 0):
        raise ValueError(f'{name}: introduce un valor finito' + (' mayor que cero.' if positive else ' no negativo.' if nonnegative else '.'))
    return result

def pascal(values):
    f = number(values['F₁ (N)'], 'F₁', nonnegative=True)
    a1 = number(values['A₁ (cm²)'], 'A₁', positive=True) * 1e-4
    a2 = number(values['A₂ (cm²)'], 'A₂', positive=True) * 1e-4
    p = f/a1
    return {'Presión transmitida': (p / 1e5, 'bar'), 'Fuerza F₂': (p*a2, 'N'), 'Relación F₂ / F₁': (a2/a1, '')}

def continuidad(values):
    d1 = number(values['Diámetro D₁ (mm)'], 'D₁', positive=True) / 1000
    d2 = number(values['Diámetro D₂ (mm)'], 'D₂', positive=True) / 1000
    v1 = number(values['Velocidad v₁ (m/s)'], 'v₁', nonnegative=True)
    a1=math.pi*d1*d1/4; a2=math.pi*d2*d2/4; q=a1*v1
    return {'Área A₁': (a1*1e4, 'cm²'), 'Área A₂': (a2*1e4, 'cm²'), 'Caudal Q': (q*60000, 'L/min'), 'Velocidad v₂': (q/a2, 'm/s')}

def bernoulli(values):
    p1=number(values['Presión p₁ (bar)'], 'p₁')*1e5
    rho=number(values['Densidad ρ (kg/m³)'], 'ρ', positive=True)
    v1=number(values['Velocidad v₁ (m/s)'], 'v₁', nonnegative=True)
    v2=number(values['Velocidad v₂ (m/s)'], 'v₂', nonnegative=True)
    z1=number(values['Altura z₁ (m)'], 'z₁'); z2=number(values['Altura z₂ (m)'], 'z₂')
    p2=p1+rho*(v1*v1-v2*v2)/2+rho*RHO_G*(z1-z2)
    return {'Presión p₂': (p2/1e5, 'bar'), 'Variación p₂ − p₁': ((p2-p1)/1e5, 'bar')}

EXERCISES={
    'Principio de Pascal': ([('F₁ (N)', '100'), ('A₁ (cm²)', '10'), ('A₂ (cm²)', '100')], pascal, 'p = F₁ / A₁ = F₂ / A₂\nPresión uniforme a la misma altura; fluido incomprensible y pérdidas despreciables.'),
    'Cambio de sección · continuidad': ([('Diámetro D₁ (mm)', '50'), ('Diámetro D₂ (mm)', '25'), ('Velocidad v₁ (m/s)', '1')], continuidad, 'Q = A₁·v₁ = A₂·v₂; A = πD²/4\nFlujo estacionario de fluido incomprensible, sin fugas.'),
    'Ecuación de Bernoulli': ([('Presión p₁ (bar)', '2'), ('Densidad ρ (kg/m³)', '1000'), ('Velocidad v₁ (m/s)', '1'), ('Velocidad v₂ (m/s)', '4'), ('Altura z₁ (m)', '0'), ('Altura z₂ (m)', '0')], bernoulli, 'p₁ + ½ρv₁² + ρgz₁ = p₂ + ½ρv₂² + ρgz₂\nFlujo estacionario, incomprensible, sin rozamiento ni bombas, sobre una misma línea de corriente. Usa presión manométrica en ambos puntos o absoluta en ambos; g = 9,81 m/s².'),
}

class PhysicsWindow(tk.Toplevel):
    def __init__(self,parent):
        super().__init__(parent); self.configure(bg='#292c32'); self.title('HidraLab · Física de fluidos'); self.geometry('1000x700'); self.minsize(750,570)
        top=ttk.Frame(self,padding=10); top.pack(fill='x'); ttk.Label(top,text='Problema:',font=('Arial',11,'bold')).pack(side='left')
        self.choice=tk.StringVar(value=next(iter(EXERCISES))); selector=ttk.Combobox(top,textvariable=self.choice,values=list(EXERCISES),state='readonly',width=35); selector.pack(side='left',padx=8); selector.bind('<<ComboboxSelected>>',lambda e:self.setup())
        body=ttk.Panedwindow(self,orient='horizontal'); body.pack(fill='both',expand=True,padx=10,pady=5)
        self.form=ttk.Frame(body,padding=10); visual=ttk.Frame(body,padding=10); body.add(self.form,weight=1); body.add(visual,weight=3)
        self.canvas=tk.Canvas(visual,bg='white',height=280,highlightthickness=1,highlightbackground='#ccd9df'); self.canvas.pack(fill='both',expand=True); self.canvas.bind('<Configure>',lambda e:self.draw())
        self.result=tk.StringVar(); ttk.Label(visual,textvariable=self.result,justify='left',font=('Arial',11,'bold'),wraplength=650).pack(anchor='w',pady=12)
        self.formula=tk.StringVar(); ttk.Label(visual,textvariable=self.formula,justify='left',wraplength=650).pack(anchor='w')
        self.setup()
    def setup(self):
        for child in self.form.winfo_children(): child.destroy()
        self.entries={}; fields,_,formula=EXERCISES[self.choice.get()]; self.formula.set(formula)
        ttk.Label(self.form,text='Datos del problema',font=('Arial',12,'bold')).pack(anchor='w')
        for label,default in fields:
            ttk.Label(self.form,text=label).pack(anchor='w',pady=(10,0)); var=tk.StringVar(value=default); self.entries[label]=var; ent=ttk.Entry(self.form,textvariable=var); ent.pack(fill='x'); ent.bind('<Return>',lambda e:self.calculate())
        ttk.Button(self.form,text='Resolver',command=self.calculate).pack(fill='x',pady=15)
        self.error=tk.StringVar(); ttk.Label(self.form,textvariable=self.error,foreground='#e69b9b',wraplength=200).pack(anchor='w'); self.calculate()
    def calculate(self):
        try: answer=EXERCISES[self.choice.get()][1]({k:v.get() for k,v in self.entries.items()})
        except (ValueError, OverflowError, ZeroDivisionError) as e: self.error.set(str(e)); self.result.set('Revisa los datos para resolver el problema.'); return
        self.error.set(''); self.answer=answer
        lines=[f'{k}: {v:.4g} {unit}' for k,(v,unit) in answer.items()]
        if self.choice.get()=='Ecuación de Bernoulli' and answer['Presión p₂'][0]<0: lines.append('p₂ negativa: comprueba si las presiones son manométricas y si las hipótesis son válidas.')
        self.result.set('\n'.join(lines)); self.draw()
    def draw(self):
        if not hasattr(self,'entries'): return
        c=self.canvas; c.delete('all'); w=max(c.winfo_width(),450); h=max(c.winfo_height(),250); blue='#218db0'; dark='#17364a'
        if self.choice.get()=='Principio de Pascal':
            c.create_rectangle(w*.12,h*.43,w*.34,h*.75,fill='#c7e9f1',outline=dark,width=2); c.create_rectangle(w*.34,h*.65,w*.6,h*.75,fill='#c7e9f1',outline=dark,width=2); c.create_rectangle(w*.6,h*.28,w*.87,h*.75,fill='#c7e9f1',outline=dark,width=2)
            c.create_line(w*.12,h*.43,w*.34,h*.43,fill=dark,width=5); c.create_line(w*.6,h*.28,w*.87,h*.28,fill=dark,width=5)
            c.create_line(w*.23,h*.12,w*.23,h*.39,fill=blue,width=4,arrow='last'); c.create_line(w*.74,h*.25,w*.74,h*.06,fill=blue,width=4,arrow='last')
            c.create_text(w*.23,h*.07,text='F₁',font=('Arial',12,'bold')); c.create_text(w*.75,h*.06,text='F₂',font=('Arial',12,'bold')); c.create_text(w*.23,h*.55,text='A₁'); c.create_text(w*.74,h*.50,text='A₂')
        else:
            c.create_polygon(w*.08,h*.33,w*.48,h*.33,w*.58,h*.42,w*.9,h*.42,w*.9,h*.62,w*.58,h*.62,w*.48,h*.7,w*.08,h*.7,fill='#d5eff4',outline=dark,width=2)
            c.create_line(w*.14,h*.52,w*.36,h*.52,fill=blue,width=4,arrow='last'); c.create_line(w*.62,h*.52,w*.82,h*.52,fill=blue,width=4,arrow='last')
            c.create_text(w*.27,h*.2,text='Punto 1: D₁, v₁, p₁, z₁',fill=dark); c.create_text(w*.74,h*.28,text='Punto 2: D₂, v₂, p₂, z₂',fill=dark)
            if self.choice.get()=='Ecuación de Bernoulli': c.create_text(w*.5,h*.84,text='Dibujo esquemático: las alturas se introducen en los datos',fill=dark)
        c.create_text(w*.5,h*.94,text='Esquema orientativo; no está a escala.',fill='#637984')
