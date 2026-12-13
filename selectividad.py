"""Calculadoras ideales para la relación de selectividad de fluidos."""
import math
import tkinter as tk
from tkinter import ttk


def area(d):
    return math.pi * (d / 1000) ** 2 / 4


def resolver(tipo, v):
    if any(not math.isfinite(x) or x < 0 for x in v):
        raise ValueError('Introduce números finitos no negativos.')
    if tipo == '1 · Cilindro: resistencia y consumo':
        d, rod, stroke, force, cycles, pressure, limit = v
        a, ar = area(d), area(rod)
        if not 0 < ar < a or not stroke or not limit: raise ValueError('Comprueba diámetros, carrera y tensión admisible.')
        stress = force / ar / 1e6
        q = (2*a-ar)*stroke/1000*cycles*1000
        return f'Área del vástago = πd²/4 = {ar*1e4:.3f} cm²\nTensión = F/A = {stress:.3f} MPa\nLímite {limit:g} MPa: {"cumple" if stress <= limit else "no cumple"}\nConsumo a presión de trabajo = (2A − Av)·carrera·ciclos = {q:.3f} L/min\nPresión introducida: {pressure:g} bar manométricos. Se desprecia pandeo.'
    if tipo == '2 · Fuerzas de un cilindro':
        d, rod, pressure = v; a, ar = area(d), area(rod)
        if not 0 <= ar < a: raise ValueError('El diámetro del vástago debe ser menor que el del émbolo.')
        return f'Área del émbolo = {a*1e4:.3f} cm²; área anular = {(a-ar)*1e4:.3f} cm²\nAvance: F = p·A = {pressure*1e5*a:.2f} N\nRetroceso: F = p·(A − Av) = {pressure*1e5*(a-ar):.2f} N\nPresión en bar manométricos; rozamiento despreciado.'
    if tipo == '3 · Carrera a partir del consumo':
        d, rod, cycles, q, pressure, patm = v; a, ar = area(d), area(rod)
        if not 0 <= ar < a or not cycles or not patm: raise ValueError('Comprueba diámetros, ciclos y presión atmosférica.')
        ratio = (pressure+patm)/patm
        stroke = q/1000/(cycles*(2*a-ar)*ratio)
        return f'Relación de presiones absolutas = (p + patm)/patm = {ratio:.4f}\nCarrera = Q normal / [ciclos·(2A − Av)·relación] = {stroke*1000:.2f} mm\nSe supone temperatura igual en ambas condiciones y aire ideal.'
    if tipo == '4 · Muelle y consumo total':
        d, stroke, load, spring, cycles, pressure, patm = v; a = area(d)
        if not a or not patm: raise ValueError('El diámetro y la presión atmosférica deben ser positivos.')
        pmin = (load+spring)/a/1e5
        q = a*stroke/1000*cycles*1000*(pressure+patm)/patm
        return f'Presión mínima = (carga + muelle)/A = {pmin:.3f} bar manométricos\nConsumo normal = A·carrera·ciclos·(p + patm)/patm = {q:,.2f} L\nPara el consumo se utiliza la presión de trabajo indicada; temperatura constante.'
    if tipo == '5 · Prensa hidráulica':
        a1, a2, force, move, newforce = v
        if not a1 or not a2: raise ValueError('Las áreas deben ser positivas.')
        return f'Fuerza pequeña = F₂·A₁/A₂ = {force*a1/a2:.2f} N\nDesplazamiento pequeño = x₂·A₂/A₁ = {move*a2/a1:.3f} m\nPara la nueva carga, manteniendo A₁ y la fuerza: A₂ = {a2*newforce/force:.2f} cm²' if force else 'La carga inicial debe ser positiva.'
    if tipo == '6 · Gato con palanca':
        db, mass, force, leverage, xa, xb = v
        if not db or not mass or not force or not leverage or not xa or not xb: raise ValueError('Todos los datos deben ser positivos.')
        da = db*math.sqrt(force*leverage/(mass*9.81))
        dav = db*math.sqrt(xb/xa)
        return f'Diámetro A por fuerzas = Dᵦ·√(F·palanca/(m·g)) = {da:.2f} mm\nDiámetro A por desplazamientos = Dᵦ·√(xᵦ/xₐ) = {dav:.2f} mm\ng = 9,81 m/s²; sin pérdidas. Son dos condiciones independientes.'
    d1, d2, v2, height, rho = v
    if not d1 or not d2 or not rho: raise ValueError('Los diámetros y la densidad deben ser positivos.')
    q = area(d2)*v2; v1 = q/area(d1); p = rho*(v2*v2-v1*v1)/2+rho*9.81*height
    return f'Caudal = A₂·v₂ = {q:.6f} m³/s = {q*60000:.2f} L/min\nVelocidad en tubería 1 = Q/A₁ = {v1:.3f} m/s\nPresión manométrica 1 = ρ(v₂²−v₁²)/2 + ρg(z₂−z₁) = {p/1e5:.3f} bar\nSalida a presión atmosférica; sin pérdidas.'


PROBLEMAS = {
    '1 · Cilindro: resistencia y consumo': [('Diámetro del émbolo (mm)',80),('Diámetro del vástago (mm)',50),('Carrera (mm)',100),('Fuerza (N)',8500),('Ciclos por minuto',10),('Presión de trabajo (bar)',30),('Tensión admisible (MPa)',10)],
    '2 · Fuerzas de un cilindro': [('Diámetro del émbolo (mm)',50),('Diámetro del vástago (mm)',10),('Presión (bar; 6 kgf/cm² = 5,884 bar)',5.88399)],
    '3 · Carrera a partir del consumo': [('Diámetro del émbolo (mm)',100),('Diámetro del vástago (mm)',20),('Ciclos por minuto',15),('Caudal normal (L/min)',583),('Presión manométrica (bar)',20),('Presión atmosférica (bar)',1.01325)],
    '4 · Muelle y consumo total': [('Diámetro del émbolo (mm)',50),('Carrera (mm)',120),('Carga resistente (N)',100),('Fuerza del muelle (N)',60),('Número de ciclos',1000000),('Presión de trabajo (bar)',0.8149),('Presión atmosférica (bar)',1.01325)],
    '5 · Prensa hidráulica': [('Área pequeña (cm²)',10),('Área grande (cm²)',250),('Carga inicial (N)',12000),('Desplazamiento grande (m)',0.1),('Nueva carga (N)',15000)],
    '6 · Gato con palanca': [('Diámetro B (mm)',80),('Masa (kg)',1000),('Fuerza manual (N)',100),('Multiplicación de la palanca',10),('Desplazamiento A (mm)',50),('Desplazamiento B (mm)',1)],
    '7 · Fuente: continuidad y Bernoulli': [('Diámetro tubería 1 (mm)',150),('Diámetro salida (mm)',50),('Velocidad salida (m/s)',12),('Altura salida − tubería (m)',9.75),('Densidad (kg/m³)',1000)],
}

class SelectividadWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title('HidraLab · Problemas de selectividad'); self.geometry('1000x700'); self.configure(bg='#292c32')
        top = ttk.Frame(self, padding=10); top.pack(fill='x')
        ttk.Label(top, text='Ejercicio:').pack(side='left')
        self.choice = tk.StringVar(value=next(iter(PROBLEMAS)))
        selector = ttk.Combobox(top, textvariable=self.choice, values=list(PROBLEMAS), state='readonly', width=42)
        selector.pack(side='left', padx=8); selector.bind('<<ComboboxSelected>>', lambda event: self.setup())
        ttk.Button(top, text='Abrir secuencia en el lienzo', command=self.open_sequence).pack(side='left', padx=8)
        body = ttk.Frame(self, padding=10); body.pack(fill='both', expand=True)
        self.form = ttk.Frame(body); self.form.pack(side='left', fill='y', padx=(0, 20))
        visual = ttk.Frame(body); visual.pack(side='left', fill='both', expand=True)
        ttk.Label(visual, text='Resultado y procedimiento', font=('Arial', 13, 'bold')).pack(anchor='w', pady=(0,10))
        self.result = tk.Text(visual, wrap='word', bg='#222730', fg='#e1e8f1', font=('Arial', 11), padx=12, pady=12, relief='flat')
        self.result.pack(fill='both', expand=True)
        self.setup()
    def open_sequence(self):
        choice = int(self.choice.get()[0])
        if choice not in (2, 3, 4):
            from tkinter import messagebox
            messagebox.showinfo('Secuencias', 'Selecciona el problema 2, 3 o 4 para abrir su secuencia en el lienzo.', parent=self)
            return
        self.master.editor.sequence_example(choice)
        self.destroy()
    def setup(self):
        for child in self.form.winfo_children(): child.destroy()
        self.entries = []
        for label, default in PROBLEMAS[self.choice.get()]:
            ttk.Label(self.form, text=label).pack(anchor='w', pady=(5,0))
            var = tk.StringVar(value=str(default)); self.entries.append(var)
            entry = ttk.Entry(self.form, textvariable=var, width=35); entry.pack(fill='x'); entry.bind('<Return>', lambda e: self.calculate())
        ttk.Button(self.form, text='Calcular', command=self.calculate).pack(fill='x', pady=12)
        self.calculate()
    def calculate(self):
        try: answer = resolver(self.choice.get(), [float(v.get().replace(',', '.')) for v in self.entries])
        except (ValueError, ZeroDivisionError, OverflowError) as exc: answer = f'Revisa los datos: {exc}'
        self.result.configure(state='normal'); self.result.delete('1.0','end'); self.result.insert('1.0',answer); self.result.configure(state='disabled')
