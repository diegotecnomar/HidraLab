"""Editor gráfico didáctico; el motor admite un único circuito de potencia."""
import tkinter as tk
import copy
import math
from tkinter import ttk, messagebox, simpledialog
from secuencias import MODOS, Sequence
from multicircuito import MultiCircuit
from circuito_logico import CircuitoLogico

TYPES = ('Fuente', 'Cilindro simple', 'Cilindro doble', 'Válvula 3/2', 'Válvula 4/2', 'Válvula 5/2', 'Final de carrera', 'Regulador de caudal', 'Regulador unidireccional', 'Válvula Y', 'Válvula O', 'Señal A', 'Señal B', 'Escape / depósito')
ACTUATORS = ('Pulsador', 'Palanca', 'Solenoide', 'Pilotaje neumático', 'Rodillo')
RETURNS = ('Muelle', 'Pulsador', 'Palanca', 'Solenoide', 'Pilotaje neumático', 'Rodillo')

class CircuitEditor(ttk.Frame):
    def __init__(self, app, parent, component_parent=None):
        super().__init__(parent); self.app=app; self.valid=False
        self.nodes={}; self.wires=[]; self.next_id=0; self.selected=None; self.pending=None; self.mode='move'; self.drag=None
        self.wire_points={}; self.undo_history=[]
        self.sequence=None; self.sequence_cylinders=[]; self.limit_return=None; self.multi=None; self.logic_circuit=None
        bar=ttk.Frame(component_parent if component_parent is not None else self, padding=(0, 10)); bar.pack(fill='x')
        heading=ttk.Frame(bar); heading.pack(fill='x',pady=(0,5))
        ttk.Label(heading,text='Componente a añadir',font=('Arial',12,'bold')).pack(side='left')
        ttk.Button(heading,text='+ Añadir',command=self.add).pack(side='right')
        self.kind=tk.StringVar(value=TYPES[0]); ttk.Label(bar,text='Elemento').pack(anchor='w'); ttk.Combobox(bar,textvariable=self.kind,values=TYPES,state='readonly').pack(fill='x')
        self.act=tk.StringVar(value=ACTUATORS[0]); ttk.Label(bar,text='Accionamiento de la válvula').pack(anchor='w',pady=(5,0)); ttk.Combobox(bar,textvariable=self.act,values=ACTUATORS,state='readonly').pack(fill='x')
        self.return_act=tk.StringVar(value=RETURNS[0]); ttk.Label(bar,text='Retorno de la válvula').pack(anchor='w',pady=(5,0)); ttk.Combobox(bar,textvariable=self.return_act,values=RETURNS,state='readonly').pack(fill='x')
        self.notice=tk.StringVar(value='Añade componentes; en Mover arrástralos. En Conectar pulsa dos puertos azules.')
        self.canvas=tk.Canvas(self,bg='#f4f5f7',highlightthickness=1,highlightbackground='#525e6f',scrollregion=(0,0,1800,1200)); self.canvas.pack(fill='both',expand=True)
        self.canvas.bind('<Button-1>',self.press); self.canvas.bind('<B1-Motion>',self.move); self.canvas.bind('<ButtonRelease-1>',lambda e:setattr(self,'drag',None))
        self.canvas.bind('<Double-Button-1>',self.add_wire_point)
        self.canvas.bind('<Delete>',lambda e:self.delete())
        self.canvas.bind('<Control-z>',lambda e:self.undo())
        self.canvas.bind('<Button-3>',self.activate_on_canvas)
        self.draw()
    def remember(self):
        self.undo_history.append((copy.deepcopy(self.nodes),copy.deepcopy(self.wires),copy.deepcopy(self.wire_points),self.next_id))
        if len(self.undo_history)>100: self.undo_history.pop(0)
    def export_drawing(self):
        return {'nodes':self.nodes,'wires':self.wires,'points':[{'wire':wire,'points':points} for wire,points in self.wire_points.items()]}
    def import_drawing(self, data):
        if not isinstance(data,dict) or not isinstance(data.get('nodes'),dict) or not isinstance(data.get('wires'),list): raise ValueError('Dibujo inválido.')
        nodes={int(i):n for i,n in data['nodes'].items()}
        if any(not isinstance(n,dict) or n.get('kind') not in TYPES or not isinstance(n.get('x'),(int,float)) or not isinstance(n.get('y'),(int,float)) for n in nodes.values()): raise ValueError('Componentes del dibujo inválidos.')
        wires=[]
        for wire in data['wires']:
            a,b=(tuple(p) for p in wire)
            if a[0] not in nodes or b[0] not in nodes or a[1] not in self.ports(nodes[a[0]]) or b[1] not in self.ports(nodes[b[0]]): raise ValueError('Conexión del dibujo inválida.')
            wires.append((a,b))
        points={}
        for entry in data.get('points',[]):
            wire=tuple(tuple(p) for p in entry['wire'])
            if wire not in wires: raise ValueError('Puntos de cable inválidos.')
            coords=[tuple(p) for p in entry['points']]
            if any(len(p)!=2 or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in p) for p in coords): raise ValueError('Punto de cable inválido.')
            points[wire]=coords
        self.remember(); self.nodes=nodes; self.wires=wires; self.wire_points=points; self.next_id=max(nodes,default=-1)+1
        self.valid=False; self.sequence=None; self.multi=None; self.logic_circuit=None; self.selected=None; self.pending=None; self.draw()
    def undo(self):
        if not self.undo_history:
            self.notice.set('No hay cambios que deshacer.'); return
        self.nodes,self.wires,self.wire_points,self.next_id=self.undo_history.pop()
        self.selected=None; self.pending=None; self.drag=None; self.valid=False; self.sequence=None; self.multi=None; self.logic_circuit=None
        self.app.running=False; self.notice.set('Cambio deshecho. Pulsa Usar montaje para volver a simular.'); self.draw()
    def set_mode(self, mode):
        self.mode=mode; self.pending=None; self.app.update_mode_buttons(mode); self.notice.set('Selecciona dos puertos azules para conectarlos. El modo Conectar permanece activo.' if mode=='wire' else 'Arrastra un componente; selecciona una línea para borrarla.'); self.draw()
    def cylinder_parameters(self):
        if not self.selected or self.selected[0]!='node' or not self.nodes[self.selected[1]]['kind'].startswith('Cilindro'):
            messagebox.showinfo('Cilindro','Selecciona primero un cilindro en modo Mover.',parent=self); return
        node=self.nodes[self.selected[1]]; values=dict(node.get('parameters',{})); current=self.app.params()
        for key,label in (('diameter','Diámetro del émbolo (mm)'),('rod','Diámetro del vástago (mm)'),('stroke','Carrera (mm)'),('load','Carga resistente (N)')):
            value=simpledialog.askfloat('Parámetros del cilindro',label,initialvalue=values.get(key,current[key]),minvalue=0,parent=self)
            if value is None: return
            values[key]=value
        test=dict(current,**values); test['kind']='Doble efecto' if node['kind']=='Cilindro doble' else 'Simple efecto'
        from model import validate
        try: validate(test)
        except ValueError as e: messagebox.showerror('Datos incorrectos',str(e),parent=self); return
        self.remember(); node['parameters']=values; self.valid=False; self.notice.set('Parámetros guardados. Pulsa Usar montaje para aplicarlos.'); self.draw()
    def activate_on_canvas(self,event):
        if not self.valid: self.notice.set('Pulsa Usar montaje antes de accionar.'); return
        for item in reversed(self.canvas.find_overlapping(event.x-6,event.y-6,event.x+6,event.y+6)):
            tags=self.canvas.gettags(item)
            ids=[int(t[1:]) for t in tags if t.startswith('n') and t[1:].isdigit()]
            if not ids: continue
            vi=ids[0]
            if self.logic_circuit:
                for port, valve in self.logic_circuit.inputs.items():
                    if vi==valve:
                        self.app.toggle_signal(self.app.input_a if port=='A' else self.app.input_b); return
            if self.multi and vi in self.multi.valve_to_cylinder and self.nodes[vi]['act'] in ('Pulsador','Palanca','Solenoide'):
                ci=self.multi.valve_to_cylinder[vi]; self.multi.directions[ci]=-1 if self.multi.directions[ci]>0 else 1
                self.app.running=True; self.app.last=None; self.notice.set('Clic derecho: cambia el sentido de la válvula seleccionada.'); return
            if self.nodes[vi]['kind'] in ('Válvula 3/2','Válvula 4/2','Válvula 5/2') and not self.sequence:
                self.app.operate(not self.app.actuated); return
    def logic_example(self):
        choice=simpledialog.askstring('Ejemplo guiado','Escribe Y para simultaneidad u O para selectora:',parent=self)
        if choice is None: return
        choice=choice.strip().upper()
        if choice not in ('Y','O'): messagebox.showerror('Ejemplo','Escribe Y u O.',parent=self); return
        self.remember(); self.wire_points={}; self.nodes.clear(); self.wires.clear(); self.next_id=0; self.valid=False; self.multi=None; self.sequence=None; self.logic_circuit=None
        source=self.create('Fuente',300,460); drain=self.create('Escape / depósito',500,460)
        a=self.create('Válvula 3/2',220,280,'Pulsador','Muelle'); b=self.create('Válvula 3/2',580,280,'Pulsador','Muelle')
        logic=self.create('Válvula '+choice,400,170); cyl=self.create('Cilindro simple',400,70)
        self.wires=[((source,'p'),(a,'P')),((source,'p'),(b,'P')),((a,'R'),(drain,'p')),((b,'R'),(drain,'p')),((a,'A'),(logic,'A')),((b,'A'),(logic,'B')),((logic,'out'),(cyl,'A'))]
        self.selected=None; self.draw(); self.notice.set('Ejemplo guiado: pulsa Usar montaje; después activa Señal A y/o B. También puedes pulsar con el botón derecho cada válvula.')
    def add(self):
        if self.kind.get() == 'Final de carrera':
            cylinders=[i for i,n in self.nodes.items() if n['kind'].startswith('Cilindro')]
            if not cylinders:
                messagebox.showinfo('Final de carrera','Añade primero un cilindro.',parent=self); return
            names=', '.join(str(i) for i in cylinders)
            target=simpledialog.askinteger('Final de carrera',f'Número del cilindro ({names}):',parent=self)
            if target is None: return
            if target not in cylinders:
                messagebox.showerror('Final de carrera','El número no corresponde a un cilindro.',parent=self); return
            self.remember(); self.sequence=None; self.valid=False
            i=self.create('Final de carrera',250,180)
            self.nodes[i]['cylinder']=target; self.draw()
            self.notice.set('Final de avance: conecta su puerto al pilotaje de retorno de la válvula.')
            return
        self.remember(); self.sequence=None
        kind=self.kind.get(); act=self.act.get() if kind.startswith('Válvula ') and kind[-3:] in ('3/2','4/2','5/2') else ''
        self.valid=False; self.create(kind,150+(self.next_id%6)*130,130+(self.next_id//6)*120,act,self.return_act.get() if act else '')
    def create(self,kind,x,y,act='',return_act=''):
        i=self.next_id; self.next_id+=1; self.nodes[i]={'kind':kind,'x':x,'y':y,'act':act,'return':return_act}; self.selected=('node',i); self.draw(); return i
    def ports(self,n):
        k=n['kind']; x=n['x']; y=n['y']
        if k.startswith('Válvula ') and k[-3:] in ('3/2','4/2','5/2'):
            if k.endswith('3/2'):
                return {'P':(x+20,y+35),'A':(x+20,y-35),'R':(x+45,y+35),'pilot':(x-80,y),'retorno':(x+85,y)}
            if k.endswith('4/2'):
                return {'P':(x+15,y+35),'A':(x+15,y-35),'B':(x+45,y-35),'R':(x+45,y+35),'pilot':(x-80,y),'retorno':(x+85,y)}
            return {'P':(x+30,y+35),'A':(x+45,y-35),'B':(x+15,y-35),'R':(x+45,y+35),'S':(x+15,y+35),'pilot':(x-80,y),'retorno':(x+85,y)}
        if k=='Cilindro simple': return {'A':(x-40,y+25)}
        if k=='Cilindro doble': return {'A':(x-40,y+25),'B':(x+40,y+25)}
        if k=='Final de carrera': return {'salida':(x,y+25)}
        if k.startswith('Regulador'): return {'in':(x-45,y),'out':(x+45,y)}
        if k in ('Válvula Y','Válvula O'): return {'A':(x-42,y),'B':(x+42,y),'out':(x,y-32)}
        return {'p':(x,y-20)}
    def draw(self):
        c=self.canvas; c.delete('all')
        for wi,(a,b) in enumerate(self.wires):
            if a[0] not in self.nodes or b[0] not in self.nodes: continue
            x1,y1=self.ports(self.nodes[a[0]])[a[1]]; x2,y2=self.ports(self.nodes[b[0]])[b[1]]
            points=self.wire_points.get((a,b),[])
            coords=[x1,y1]+[v for point in points for v in point]+[x2,y2]
            energized=False
            if self.valid and self.logic_circuit:
                circuit=self.logic_circuit
                energized=any((port=='P' and node in circuit.inputs.values()) or (port=='A' and ((node==circuit.inputs['A'] and circuit.a) or (node==circuit.inputs['B'] and circuit.b))) or (node==circuit.cylinder and circuit.active) for node,port in (a,b))
            c.create_line(*coords,fill='#dc702e' if self.selected==('wire',wi) else ('#d22f27' if energized else '#33677d'),width=3,tags=('wire',f'w{wi}'))
            if self.selected==('wire',wi):
                for pi,(px,py) in enumerate(points):
                    c.create_oval(px-5,py-5,px+5,py+5,fill='#dc702e',outline='white',tags=('bend',f'w{wi}',f'b{pi}'))
        for i,n in self.nodes.items():
            x,y,k=n['x'],n['y'],n['kind']; tag=('node',f'n{i}'); ink='#db772a' if self.selected==('node',i) else '#17364a'
            if k.startswith('Válvula ') and k[-3:] in ('3/2','4/2','5/2'):
                c.create_rectangle(x-60,y-25,x,y+25,outline=ink,width=2,tags=tag); c.create_rectangle(x,y-25,x+60,y+25,outline=ink,width=2,tags=tag)
                if k[-3:]=='3/2':
                    # The spring-side square is the normal position: A → R,
                    # with P closed. The actuated position connects P → A.
                    c.create_line(x-40,y+25,x-40,y-24,arrow='last',fill=ink,width=2,tags=tag)
                    c.create_line(x-15,y+25,x-15,y+15,fill=ink,width=2,tags=tag)
                    c.create_line(x-22,y+15,x-8,y+15,fill=ink,width=2,tags=tag)
                    c.create_line(x+20,y-25,x+45,y+24,arrow='last',fill=ink,width=2,tags=tag)
                    c.create_line(x+20,y+25,x+20,y+15,fill=ink,width=2,tags=tag)
                    c.create_line(x+13,y+15,x+27,y+15,fill=ink,width=2,tags=tag)
                    for px,ya,yb in ((x+20,y-25,y-35),(x+20,y+25,y+35),(x+45,y+25,y+35)):
                        c.create_line(px,ya,px,yb,fill=ink,width=2,tags=tag)
                elif k[-3:]=='4/2':
                    # Actuated: P → A and B → R. Rest: P → B and A → R.
                    c.create_line(x-45,y+25,x-45,y-24,arrow='last',fill=ink,width=2,tags=tag)
                    c.create_line(x-15,y-25,x-15,y+24,arrow='last',fill=ink,width=2,tags=tag)
                    c.create_line(x+15,y+25,x+45,y-24,arrow='last',fill=ink,width=2,tags=tag)
                    c.create_line(x+15,y-25,x+45,y+24,arrow='last',fill=ink,width=2,tags=tag)
                    for px,ya,yb in ((x+15,y-25,y-35),(x+45,y-25,y-35),(x+15,y+25,y+35),(x+45,y+25,y+35)):
                        c.create_line(px,ya,px,yb,fill=ink,width=2,tags=tag)
                else:
                    # Actuated: P → A, B → S, R blocked. Rest: P → B,
                    # A → R, S blocked. Ports are shown on the rest square.
                    c.create_line(x-30,y+25,x-15,y-24,arrow='last',fill=ink,width=2,tags=tag)
                    c.create_line(x-45,y-25,x-45,y+24,arrow='last',fill=ink,width=2,tags=tag)
                    c.create_line(x-15,y+25,x-15,y+15,fill=ink,width=2,tags=tag)
                    c.create_line(x-21,y+15,x-9,y+15,fill=ink,width=2,tags=tag)
                    c.create_line(x+30,y+25,x+15,y-24,arrow='last',fill=ink,width=2,tags=tag)
                    c.create_line(x+45,y-25,x+45,y+24,arrow='last',fill=ink,width=2,tags=tag)
                    c.create_line(x+15,y+25,x+15,y+15,fill=ink,width=2,tags=tag)
                    c.create_line(x+9,y+15,x+21,y+15,fill=ink,width=2,tags=tag)
                    for px,ya,yb in ((x+15,y-25,y-35),(x+45,y-25,y-35),(x+15,y+25,y+35),(x+30,y+25,y+35),(x+45,y+25,y+35)):
                        c.create_line(px,ya,px,yb,fill=ink,width=2,tags=tag)
                c.create_line(x-80,y,x-60,y,fill=ink,width=2,tags=tag)
                if n['return'] == 'Muelle': c.create_line(x+60,y,x+66,y-7,x+72,y+7,x+78,y-7,x+84,y,fill=ink,tags=tag)
                else: c.create_line(x+60,y,x+80,y,fill=ink,width=2,tags=tag)
            elif k.startswith('Cilindro'):
                c.create_rectangle(x-50,y-20,x+50,y+20,outline=ink,width=2,tags=tag); pos=self.logic_circuit.position if self.logic_circuit and self.valid and i==self.logic_circuit.cylinder else (self.multi.positions.get(i,0) if self.multi and self.valid else ((self.sequence.a if i==self.sequence_cylinders[0] else self.sequence.b) if self.sequence and i in self.sequence_cylinders else (self.app.position if self.valid else 0))); piston=x-40+80*pos; c.create_line(piston,y-20,piston,y+20,fill=ink,width=3,tags=tag); c.create_line(piston,y,x+65+80*pos,y,fill=ink,width=4,tags=tag)
                c.create_line(x-40,y+20,x-40,y+25,fill=ink,width=2,tags=tag)
                if k=='Cilindro doble': c.create_line(x+40,y+20,x+40,y+25,fill=ink,width=2,tags=tag)
                else:
                    start=min(piston+5,x+43); end=x+48
                    if end-start>12:
                        step=(end-start)/6
                        c.create_line(start,y,start+step,y-10,start+2*step,y+10,start+3*step,y-10,start+4*step,y+10,start+5*step,y-10,end,y,fill=ink,width=1,tags=tag)
            elif k=='Final de carrera':
                active=self.valid and ((self.multi.positions.get(n.get('cylinder'),0)>=1) if self.multi else (n.get('cylinder') in self.nodes and self.app.position>=1 and not self.sequence))
                c.create_rectangle(x-22,y-16,x+22,y+16,outline=ink,fill='#bfe8c9' if active else '#f4f5f7',width=2,tags=tag)
                c.create_line(x-13,y+8,x+13,y-8,fill=ink,width=2,tags=tag)
                c.create_text(x,y,text='FC',fill=ink,tags=tag)
            elif k.startswith('Regulador'):
                c.create_line(x-40,y,x+40,y,fill=ink,width=2,tags=tag); c.create_line(x-15,y-13,x,y,x-15,y+13,fill=ink,width=2,tags=tag); c.create_line(x+15,y-13,x,y,x+15,y+13,fill=ink,width=2,tags=tag); c.create_line(x-20,y+20,x+20,y-20,arrow='last',fill=ink,width=2,tags=tag)
                if k.endswith('unidireccional'):
                    c.create_line(x-35,y,x-35,y+27,x+35,y+27,x+35,y,fill=ink,width=2,tags=tag)
                    c.create_oval(x-5,y+22,x+5,y+32,outline=ink,width=2,tags=tag)
                    c.create_line(x+7,y+20,x+7,y+34,fill=ink,width=2,tags=tag)
            elif k in ('Válvula Y','Válvula O'):
                c.create_rectangle(x-32,y-17,x+32,y+17,outline=ink,width=2,tags=tag)
                c.create_line(x-42,y,x+42,y,fill=ink,width=2,tags=tag)
                c.create_line(x,y-32,x,y-17,fill=ink,width=2,tags=tag)
                if k=='Válvula O':
                    c.create_line(x-14,y-11,x-25,y,x-14,y+11,fill=ink,width=2,tags=tag)
                    c.create_oval(x-22,y-8,x-6,y+8,outline=ink,fill='#f4f5f7',width=2,tags=tag)
                    c.create_line(x+15,y-10,x+25,y,x+15,y+10,fill=ink,width=2,tags=tag)
                else:
                    c.create_line(x-24,y-12,x-24,y+12,fill=ink,width=2,tags=tag)
                    c.create_line(x+24,y-12,x+24,y+12,fill=ink,width=2,tags=tag)
                    for px in (x-16,x+16):
                        c.create_line(px,y-17,px,y-8,fill=ink,width=2,tags=tag)
                        c.create_line(px,y+8,px,y+17,fill=ink,width=2,tags=tag)
            elif k=='Escape / depósito':
                c.create_line(x,y-20,x,y-8,fill=ink,width=2,tags=tag)
                c.create_line(x-18,y-8,x+18,y-8,fill=ink,width=2,tags=tag)
                c.create_line(x-12,y-8,x,y+5,x+12,y-8,fill=ink,width=2,tags=tag)
            elif k=='Fuente':
                c.create_oval(x-16,y-16,x+16,y+16,outline=ink,width=2,tags=tag)
                c.create_oval(x-3,y-3,x+3,y+3,fill=ink,outline=ink,tags=tag)
                c.create_line(x,y-16,x,y-20,fill=ink,width=2,tags=tag)
            else:
                c.create_oval(x-20,y-20,x+20,y+20,outline=ink,width=2,tags=tag); c.create_text(x,y,text={'Fuente':'P','Escape / depósito':'T','Señal A':'A','Señal B':'B'}.get(k,''),fill=ink,tags=tag)
            c.create_text(x,y+52,text=k+(f' #{i}' if k.startswith('Cilindro') or k in ('Válvula 3/2','Válvula 4/2','Válvula 5/2') else (f" → cilindro #{n.get('cylinder','?')} · avance" if k=='Final de carrera' else ''))+(' · '+n['act']+' / '+n['return'] if n['act'] else ''),fill=ink,font=('Arial',8),tags=tag)
            for name,(px,py) in self.ports(n).items():
                c.create_oval(px-5,py-5,px+5,py+5,fill='#1487c1',outline='white',tags=('port',f'n{i}',f'p{name}')); c.create_text(px+8,py-8,text=name,anchor='w',fill='#176486',font=('Arial',8))
    def press(self,e):
        self.canvas.focus_set()
        items=self.canvas.find_overlapping(e.x-6,e.y-6,e.x+6,e.y+6)
        if self.mode=='wire':
            for item in reversed(items):
                tags=self.canvas.gettags(item)
                if 'port' in tags:
                    n=int(next(t[1:] for t in tags if t.startswith('n'))); port=next(t[1:] for t in tags if t.startswith('p') and t!='port'); endpoint=(n,port)
                    if self.pending is None: self.pending=endpoint; self.notice.set('Ahora selecciona el segundo puerto.')
                    elif self.pending!=endpoint:
                        if self.pending[0]!=endpoint[0] and (self.pending,endpoint) not in self.wires and (endpoint,self.pending) not in self.wires:
                            self.remember(); self.wires.append((self.pending,endpoint)); self.valid=False; self.sequence=None
                        self.pending=None; self.notice.set('Conexión añadida. Selecciona otros dos puertos o pulsa Mover para terminar.')
                    self.draw(); return
            return
        for item in reversed(items):
            tags=self.canvas.gettags(item)
            if 'bend' in tags:
                wi=int(next(t[1:] for t in tags if t.startswith('w'))); pi=int(next(t[1:] for t in tags if t.startswith('b') and t!='bend'))
                self.selected=('wire',wi); self.drag=('bend',wi,pi); self.drag_recorded=False; return
            for t in tags:
                if t.startswith('n') and t[1:].isdigit():
                    i=int(t[1:]); self.selected=('node',i); self.drag=('node',i,e.x-self.nodes[i]['x'],e.y-self.nodes[i]['y']); self.drag_recorded=False; self.draw(); return
                if t.startswith('w') and t[1:].isdigit(): self.selected=('wire',int(t[1:])); self.draw(); return
        self.selected=None; self.draw()
    def move(self,e):
        if self.drag:
            if not self.drag_recorded: self.remember(); self.drag_recorded=True
            if self.drag[0]=='bend':
                _,wi,pi=self.drag; self.wire_points[self.wires[wi]][pi]=(e.x,e.y)
            else:
                _,i,dx,dy=self.drag; self.nodes[i]['x']=max(85,e.x-dx); self.nodes[i]['y']=max(60,e.y-dy)
            self.draw()
    def add_wire_point(self,e):
        if self.mode!='move': return
        for item in reversed(self.canvas.find_overlapping(e.x-6,e.y-6,e.x+6,e.y+6)):
            tags=self.canvas.gettags(item)
            if 'wire' not in tags: continue
            wi=int(next(t[1:] for t in tags if t.startswith('w') and t[1:].isdigit())); a,b=self.wires[wi]
            points=self.wire_points.get((a,b),[]); path=[self.ports(self.nodes[a[0]])[a[1]]]+points+[self.ports(self.nodes[b[0]])[b[1]]]
            def distance(segment):
                (x1,y1),(x2,y2)=segment; dx=x2-x1; dy=y2-y1
                t=max(0,min(1,((e.x-x1)*dx+(e.y-y1)*dy)/(dx*dx+dy*dy))) if dx or dy else 0
                return (e.x-x1-t*dx)**2+(e.y-y1-t*dy)**2
            index=min(range(len(path)-1),key=lambda j:distance((path[j],path[j+1])))
            self.remember(); self.wire_points.setdefault((a,b),[]).insert(index,(e.x,e.y)); self.selected=('wire',wi); self.draw()
            self.notice.set('Arrastra los puntos naranjas para ajustar el cable.'); return 'break'
    def delete(self):
        if not self.selected: return
        self.remember()
        self.sequence=None
        self.valid=False
        kind,i=self.selected
        if kind=='node': self.nodes.pop(i,None); self.wires=[w for w in self.wires if i not in (w[0][0],w[1][0])]
        else: self.wires.pop(i)
        self.wire_points={w:p for w,p in self.wire_points.items() if w in self.wires}
        self.selected=None; self.draw()
    def example(self, double=False):
        self.remember(); self.wire_points={}
        self.sequence=None
        self.valid=False; self.nodes.clear(); self.wires.clear(); self.next_id=0
        src=self.create('Fuente',120,300); v=self.create('Válvula 4/2' if double else 'Válvula 3/2',400,250,'Pulsador','Muelle'); cyl=self.create('Cilindro doble' if double else 'Cilindro simple',650,110); out=self.create('Escape / depósito',260,350)
        self.wires=[((src,'p'),(v,'P')),((v,'A'),(cyl,'A')),((v,'R'),(out,'p'))]
        if double: self.wires.append(((v,'B'),(cyl,'B')))
        self.selected=None; self.draw(); self.notice.set('Pulsa Usar montaje para comprobar el circuito; después mantén pulsado Accionar.')
    def sequence_example(self, choice=None):
        if choice is None:
            choice = simpledialog.askinteger('Secuencia de selectividad', 'Elige un ejercicio: 2 (dos cilindros), 3 (pulsador) o 4 (ciclo continuo).', parent=self, minvalue=2, maxvalue=4)
        if choice is None: return
        self.remember(); self.wire_points={}
        self.app.running=False; self.valid=False; self.nodes.clear(); self.wires.clear(); self.next_id=0; self.sequence=None; self.multi=None; self.logic_circuit=None
        count=2 if choice==2 else 1
        self.sequence_cylinders=[]
        source=self.create('Fuente',100,380)
        for index in range(count):
            x=300+index*400
            valve=self.create('Válvula 3/2' if choice==4 else 'Válvula 4/2',x,270,'Pulsador','Muelle')
            cylinder=self.create('Cilindro simple' if choice==4 else 'Cilindro doble',x+70,120)
            drain=self.create('Escape / depósito',x-100,410)
            self.wires.extend([((source,'p'),(valve,'P')),((valve,'A'),(cylinder,'A')),((valve,'R'),(drain,'p'))])
            if choice!=4: self.wires.append(((valve,'B'),(cylinder,'B')))
            self.sequence_cylinders.append(cylinder)
        self.sequence=Sequence(MODOS[choice-2]); self.selected=None; self.valid=True
        self.notice.set('Secuencia predefinida: pulsa Mantener pulsado para iniciar. Los pilotajes automáticos no están dibujados; animación orientativa.')
        self.app.state.set('Secuencia lista'); self.draw()
    def apply(self):
        try: self.apply_checked()
        except ValueError as e: messagebox.showerror('Montaje incompleto',str(e),parent=self)
    def apply_checked(self):
        # Exact supported topology; wires must connect ports directly, without implicit junctions.
        valves=[(i,n) for i,n in self.nodes.items() if n['kind'] in ('Válvula 3/2','Válvula 4/2','Válvula 5/2')]
        cylinders=[(i,n) for i,n in self.nodes.items() if n['kind'].startswith('Cilindro')]
        sources=[i for i,n in self.nodes.items() if n['kind']=='Fuente']; drains=[i for i,n in self.nodes.items() if n['kind']=='Escape / depósito']
        self.valid=False; self.multi=None; self.sequence=None; self.logic_circuit=None
        if len(valves)==2 and len(cylinders)==1:
            circuit=CircuitoLogico(self.nodes,self.wires)
            self.app.vars['kind'].set('Simple efecto'); self.app.regulator.set('Sin regulador')
            for key,value in self.nodes[circuit.cylinder].get('parameters',{}).items(): self.app.vars[key].set(str(value))
            if not self.app.update_results(): raise ValueError('Revisa los parámetros del circuito.')
            self.app.input_a.set(False); self.app.input_b.set(False); self.app.logic.set('Sin lógica')
            self.logic_circuit=circuit; self.valid=True; self.app.running=False
            self.app.logic_status.set(f"{circuit.kind}: salida 0")
            self.notice.set(f"Montaje comprobado. Pulsa los botones Señal A y Señal B en Condiciones de simulación: A controla la válvula #{circuit.inputs['A']} y B la #{circuit.inputs['B']}. Vuelve a pulsarlos para soltarlos.")
            self.draw(); return
        if len(cylinders)>1:
            if not self.app.update_results(): raise ValueError('Revisa los parámetros del circuito.')
            from model import validate
            for _,node in cylinders:
                params=dict(self.app.p,**node.get('parameters',{})); params['kind']='Doble efecto' if node['kind']=='Cilindro doble' else 'Simple efecto'; validate(params)
            self.multi=MultiCircuit(self.nodes,self.wires); self.valid=True; self.app.running=False
            self.notice.set('Montaje comprobado. Mantén pulsado Accionar para mover las válvulas manuales; los finales pilotan las válvulas conectadas.')
            self.draw(); return
        if len(valves)!=1 or len(cylinders)!=1 or len(sources)!=1: raise ValueError('El simulador necesita exactamente una fuente, una válvula direccional y un cilindro.')
        vi,v=valves[0]; ci,c=cylinders[0]; code=v['kind'][-3:]; double=c['kind']=='Cilindro doble'
        for key,value in c.get('parameters',{}).items(): self.app.vars[key].set(str(value))
        if (code=='3/2')==double: raise ValueError('Usa 3/2 con cilindro simple, o 4/2/5/2 con doble efecto.')
        def connected(a,b): return (a,b) in self.wires or (b,a) in self.wires
        limits=[(i,n) for i,n in self.nodes.items() if n['kind']=='Final de carrera']
        if limits:
            if len(limits)!=1 or limits[0][1].get('cylinder')!=ci or not connected((limits[0][0],'salida'),(vi,'retorno')):
                raise ValueError('Conecta un único final de carrera del cilindro al puerto retorno de su válvula.')
            if not double or v['return'] != 'Pilotaje neumático':
                raise ValueError('El retorno automático requiere cilindro doble y retorno por pilotaje neumático.')
        regs=[(i,n) for i,n in self.nodes.items() if n['kind'].startswith('Regulador')]
        if len(regs)>1: raise ValueError('El simulador admite un regulador como máximo.')
        if regs:
            ri,reg=regs[0]; source_ok=connected((sources[0],'p'),(ri,'in')) and connected((ri,'out'),(vi,'P'))
        else: source_ok=connected((sources[0],'p'),(vi,'P'))
        if not source_ok or not connected((vi,'A'),(ci,'A')) or (double and not connected((vi,'B'),(ci,'B'))): raise ValueError('Conecta fuente → P, A → cámara A y, en doble efecto, B → cámara B. El regulador se conecta entre fuente y P.')
        for port in (('R','S') if code=='5/2' else ('R',)):
            if not any(connected((vi,port),(d,'p')) for d in drains): raise ValueError('Conecta cada escape R/S a un escape o depósito.')
        logs=[(i,n) for i,n in self.nodes.items() if n['kind'] in ('Válvula Y','Válvula O')]
        if len(logs)>1: raise ValueError('El simulador admite una válvula lógica como máximo.')
        if logs:
            li,logic=logs[0]; a=[i for i,n in self.nodes.items() if n['kind']=='Señal A']; b=[i for i,n in self.nodes.items() if n['kind']=='Señal B']
            if len(a)!=1 or len(b)!=1 or not connected((a[0],'p'),(li,'A')) or not connected((b[0],'p'),(li,'B')) or not connected((li,'out'),(vi,'pilot')): raise ValueError('Conecta Señal A y B a la lógica y su salida al pilotaje de la válvula.')
            if v['return'] != 'Muelle': raise ValueError('La lógica requiere un accionamiento con muelle.')
        app=self.app; app.vars['kind'].set('Doble efecto' if double else 'Simple efecto'); app.valve.set(code); app.actuator.set(v['act']); app.return_actuator.set(v['return']); app.connect_example(); app.valve.set(code)
        if code=='4/2': app.connections['Segundo escape'].set('—')
        app.regulator.set(regs[0][1]['kind'] if regs else 'Sin regulador')
        app.logic.set(('Y (simultaneidad)' if logs[0][1]['kind']=='Válvula Y' else 'O (selectora)') if logs else 'Sin lógica'); app.input_a.set(False); app.input_b.set(False)
        app.update_results(); app.check_circuit(); self.limit_return=limits[0][0] if limits else None; self.valid=True; self.draw()
        self.notice.set('Montaje comprobado. Activa los botones Señal A y Señal B en Condiciones de simulación para gobernar la válvula lógica.' if logs else 'Montaje comprobado. Mantén pulsado Accionar; suelta para el retorno por muelle o pulsa Retorno si tiene otro accionamiento.')
