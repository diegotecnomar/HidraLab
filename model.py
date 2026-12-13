import math

PRESETS = {
    'Neumática · cilindro de simple efecto': dict(medium='Aire', kind='Simple efecto', pressure=6, diameter=40, rod=0, stroke=100, flow=6, load=200),
    'Neumática · cilindro de doble efecto': dict(medium='Aire', kind='Doble efecto', pressure=6, diameter=40, rod=16, stroke=100, flow=6, load=200),
    'Hidráulica · prensa': dict(medium='Aceite', kind='Doble efecto', pressure=100, diameter=80, rod=30, stroke=150, flow=12, load=10000),
    'Hidráulica · elevador': dict(medium='Aceite', kind='Simple efecto', pressure=80, diameter=100, rod=0, stroke=200, flow=15, load=15000),
}

def calculate(p):
    """SI internally: bar, mm and L/min at the interface. Ideal constant flow."""
    pressure = p['pressure'] * 1e5
    area = math.pi * (p['diameter'] / 1000) ** 2 / 4
    rod_area = math.pi * (p['rod'] / 1000) ** 2 / 4
    annular = area - rod_area
    flow = p['flow'] / 60000
    return {'area': area, 'annular': annular, 'force_out': pressure * area,
            'force_in': pressure * annular if p['kind'] == 'Doble efecto' else 0,
            'speed_out': flow / area, 'speed_in': flow / annular if p['kind'] == 'Doble efecto' else 0,
            'time_out': p['stroke'] / 1000 * area / flow,
            'time_in': p['stroke'] / 1000 * annular / flow if p['kind'] == 'Doble efecto' else 0,
            'required_pressure': p['load'] / area / 1e5}

def validate(p):
    for key in ('pressure', 'diameter', 'stroke', 'flow'):
        if not math.isfinite(p[key]) or p[key] <= 0:
            raise ValueError('La presión, el diámetro, la carrera y el caudal deben ser números positivos.')
    for key in ('rod', 'load'):
        if not math.isfinite(p[key]) or p[key] < 0:
            raise ValueError('El diámetro del vástago y la carga no pueden ser negativos.')
    if p['rod'] >= p['diameter']:
        raise ValueError('El diámetro del vástago debe ser menor que el del pistón.')
    if p['medium'] not in ('Aire', 'Aceite') or p['kind'] not in ('Simple efecto', 'Doble efecto'):
        raise ValueError('Fluido o tipo de cilindro desconocido.')


# Ports of the supported directional valves: P supply, A/B work, R/S exhaust.
VALVES = {'3/2': ('P', 'A', 'R'), '4/2': ('P', 'A', 'B', 'R'), '5/2': ('P', 'A', 'B', 'R', 'S')}

def circuit_direction(kind, valve, connections, actuated):
    """Return direction and diagnosis for an explicitly connected simple circuit."""
    if valve not in VALVES:
        return 0, 'Selecciona una válvula.'
    expected = {'Fuente': 'P', 'Cámara posterior': 'A', 'Escape / depósito': 'R'}
    if kind == 'Doble efecto':
        if valve == '3/2':
            return 0, 'Una 3/2 no controla las dos cámaras de este cilindro.'
        expected['Cámara del vástago'] = 'B'
        if valve == '5/2': expected['Segundo escape'] = 'S'
    elif valve != '3/2':
        return 0, 'Para este montaje de simple efecto utiliza una válvula 3/2.'
    missing = [f'{name} → {port}' for name, port in expected.items() if connections.get(name) != port]
    if missing:
        return 0, 'Revisa las conexiones: ' + ', '.join(missing)
    return (1 if actuated else -1), ('P → A: avance' if actuated else ('A → R: retorno por muelle' if kind == 'Simple efecto' else 'P → B y A → R: retroceso'))

def effective_flow(flow, regulator, opening):
    """Ideal linear restriction; opening is a percentage of the specified flow."""
    if regulator == 'Sin regulador': return flow
    if regulator not in ('Regulador de caudal', 'Regulador unidireccional'):
        raise ValueError('Regulador desconocido.')
    if not math.isfinite(opening) or not 0 <= opening <= 100:
        raise ValueError('La apertura debe estar entre 0 y 100 %.')
    return flow * opening / 100

def logic_signal(kind, a, b):
    if kind == 'Sin lógica': return False
    if kind == 'Y (simultaneidad)': return bool(a and b)
    if kind == 'O (selectora)': return bool(a or b)
    raise ValueError('Válvula lógica desconocida.')
