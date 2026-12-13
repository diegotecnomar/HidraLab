"""Dos válvulas 3/2 y una válvula lógica alimentan un cilindro simple."""

class CircuitoLogico:
    def __init__(self, nodes, wires):
        def connected(a,b): return (a,b) in wires or (b,a) in wires
        def find(kind): return [i for i,n in nodes.items() if n['kind'] in kind]
        valves=find(('Válvula 3/2',)); logic=find(('Válvula Y','Válvula O')); cylinders=find(('Cilindro simple',)); sources=find(('Fuente',)); drains=find(('Escape / depósito',))
        if len(valves)!=2 or len(logic)!=1 or len(cylinders)!=1 or len(sources)!=1 or not drains or len(nodes)!=len(valves)+len(logic)+len(cylinders)+len(sources)+len(drains):
            raise ValueError('Este montaje necesita dos válvulas 3/2, una válvula Y u O, un cilindro simple, una fuente y al menos un escape.')
        li=logic[0]; ci=cylinders[0]; source=sources[0]
        if not connected((li,'out'),(ci,'A')): raise ValueError('Conecta la salida de la válvula lógica a la cámara del cilindro.')
        self.inputs={}
        allowed={frozenset(((li,'out'),(ci,'A')))}
        for port in ('A','B'):
            matches=[vi for vi in valves if connected((vi,'A'),(li,port))]
            if len(matches)!=1 or matches[0] in self.inputs.values(): raise ValueError('Conecta cada entrada de la válvula lógica a una válvula 3/2 distinta.')
            vi=matches[0]; valve=nodes[vi]
            if valve['act']!='Pulsador' or valve['return']!='Muelle': raise ValueError('Usa dos válvulas 3/2 con pulsador y retorno por muelle.')
            if not connected((vi,'P'),(source,'p')): raise ValueError('Conecta P de cada válvula a la fuente.')
            if not any(connected((vi,'R'),(d,'p')) for d in drains): raise ValueError('Conecta el escape R de cada válvula.')
            self.inputs[port]=vi
            allowed.add(frozenset(((vi,'A'),(li,port))))
            allowed.add(frozenset(((vi,'P'),(source,'p'))))
            allowed.update(frozenset(((vi,'R'),(d,'p'))) for d in drains)
        if any(frozenset(w) not in allowed for w in wires): raise ValueError('El montaje contiene conexiones que este simulador no interpreta.')
        self.kind=nodes[li]['kind']; self.cylinder=ci
        self.a=False; self.b=False; self.position=0.0
    @property
    def active(self): return (self.a and self.b) if self.kind=='Válvula Y' else (self.a or self.b)
    def step(self,dt,out_time,return_time=2.0):
        direction=1 if self.active else -1
        self.position=max(0.0,min(1.0,self.position+direction*dt/(out_time if direction>0 else return_time)))
