"""Circuitos ideales independientes con señales de final de carrera."""


def construir(nodes, wires):
    def conectado(a, b): return (a, b) in wires or (b, a) in wires
    cylinders = {i: n for i, n in nodes.items() if n['kind'].startswith('Cilindro')}
    valves = {i: n for i, n in nodes.items() if n['kind'] in ('Válvula 3/2', 'Válvula 4/2', 'Válvula 5/2')}
    sources = [i for i,n in nodes.items() if n['kind']=='Fuente']
    drains = [i for i,n in nodes.items() if n['kind']=='Escape / depósito']
    supported = {'Fuente', 'Escape / depósito', 'Cilindro simple', 'Cilindro doble', 'Válvula 3/2', 'Válvula 4/2', 'Válvula 5/2', 'Final de carrera'}
    if any(n['kind'] not in supported for n in nodes.values()): raise ValueError('Con varios cilindros solo se admiten fuentes, escapes, cilindros, válvulas y finales de carrera.')
    if not cylinders or len(cylinders)!=len(valves) or not sources: raise ValueError('Cada cilindro necesita una válvula y alimentación.')
    pairs={}
    for vi,v in valves.items():
        code=v['kind'][-3:]
        matched=[ci for ci,c in cylinders.items() if conectado((vi,'A'),(ci,'A')) and (c['kind']=='Cilindro simple' or conectado((vi,'B'),(ci,'B')))]
        if len(matched)!=1 or matched[0] in pairs: raise ValueError('Conecta A y B de cada válvula a las cámaras del mismo cilindro, sin compartir válvulas.')
        ci=matched[0]; double=cylinders[ci]['kind']=='Cilindro doble'
        if (code=='3/2')==double: raise ValueError('Usa 3/2 para simple efecto y 4/2 o 5/2 para doble efecto.')
        if not any(conectado((s,'p'),(vi,'P')) for s in sources): raise ValueError('Conecta P de cada válvula a una fuente.')
        for port in (('R','S') if code=='5/2' else ('R',)):
            if not any(conectado((vi,port),(d,'p')) for d in drains): raise ValueError('Conecta todos los escapes R y S.')
        pairs[ci]=vi
    triggers={}
    for i,n in nodes.items():
        if n['kind']!='Final de carrera': continue
        ci=n.get('cylinder')
        if ci not in cylinders: raise ValueError('Un final de carrera apunta a un cilindro inexistente.')
        targets=[(vi,port) for vi in valves for port in ('pilot','retorno') if conectado((i,'salida'),(vi,port))]
        if not targets: raise ValueError('Conecta la salida de cada final a un pilotaje de válvula.')
        for vi,port in targets:
            v=valves[vi]
            if port=='retorno' and v['return']!='Pilotaje neumático': raise ValueError('El retorno conectado debe ser de pilotaje neumático.')
            if port=='pilot' and v['act']!='Pilotaje neumático': raise ValueError('El accionamiento conectado debe ser de pilotaje neumático.')
        triggers.setdefault(ci,[]).extend(targets)
    allowed=set()
    for ci,vi in pairs.items():
        allowed.update((frozenset(((vi,'A'),(ci,'A'))), frozenset(((vi,'B'),(ci,'B')))))
        allowed.update(frozenset(((vi,'P'),(s,'p'))) for s in sources)
        allowed.update(frozenset(((vi,p),(d,'p'))) for p in ('R','S') for d in drains)
    for ci,targets in triggers.items():
        for i,n in nodes.items():
            if n['kind']=='Final de carrera' and n.get('cylinder')==ci:
                for vi,port in targets: allowed.add(frozenset(((i,'salida'),(vi,port))))
    if any(frozenset(w) not in allowed for w in wires): raise ValueError('Hay conexiones adicionales que este simulador no interpreta.')
    return pairs,triggers

class MultiCircuit:
    def __init__(self,nodes,wires):
        self.nodes=nodes; self.pairs,self.triggers=construir(nodes,wires)
        self.positions={ci:0.0 for ci in self.pairs}; self.directions={ci:0 for ci in self.pairs}
        self.valve_to_cylinder={vi:ci for ci,vi in self.pairs.items()}
    def press(self):
        for ci,vi in self.pairs.items():
            if self.nodes[vi]['act'] in ('Pulsador','Palanca','Solenoide'): self.directions[ci]=1
    def release(self):
        for ci,vi in self.pairs.items():
            if self.nodes[vi]['act']=='Pulsador' and self.nodes[vi]['return']=='Muelle': self.directions[ci]=-1
    def reset(self):
        for ci in self.pairs: self.positions[ci]=0.0; self.directions[ci]=0
    def step(self,dt,out_time,in_time):
        events=[]
        for ci in self.pairs:
            direction=self.directions[ci]
            if not direction: continue
            outgoing=out_time[ci] if isinstance(out_time,dict) else out_time
            incoming=in_time[ci] if isinstance(in_time,dict) else in_time
            old=self.positions[ci]; duration=outgoing if direction>0 else (2.0 if self.nodes[ci]['kind']=='Cilindro simple' else incoming)
            new=max(0.0,min(1.0,old+direction*dt/duration)); self.positions[ci]=new
            if direction>0 and old<1 and new>=1: events.extend(self.triggers.get(ci,[])); self.directions[ci]=0
            elif direction<0 and new<=0: self.directions[ci]=0
        for vi,port in events:
            self.directions[self.valve_to_cylinder[vi]]=1 if port=='pilot' else -1
