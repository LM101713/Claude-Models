"""One restrained palette for the whole film.

Painted structure is warm white, composite structure is graphite, propellants and
their lines use the same two colours everywhere (LOX blue, RP-1 amber), and every
cut face is the same muted red, as in a printed cutaway drawing.
"""
from .geo import mat

COLORS = {
    'paint':      ('#d9d6cf', 0.45, 0.0),
    'paint_dim':  ('#bdbab3', 0.5, 0.0),
    'graphite':   ('#2e3033', 0.55, 0.0),
    'stringer':   ('#8f9396', 0.5, 0.3),
    'alu':        ('#a7abae', 0.42, 0.55),
    'alu_inner':  ('#7d8286', 0.5, 0.4),
    'cut':        ('#b8483a', 0.7, 0.0),
    'lox':        ('#6f9cc4', 0.35, 0.0),
    'rp1':        ('#c4923f', 0.35, 0.0),
    'copv':       ('#3c3f43', 0.45, 0.1),
    'avionics':   ('#55595e', 0.6, 0.0),
    'copper':     ('#b8724a', 0.35, 0.8),
    'nozzle':     ('#3d3a38', 0.45, 0.3),
    'niobium':    ('#6e6b68', 0.38, 0.6),
    'steel':      ('#9a9ea2', 0.35, 0.7),
    'dark_steel': ('#4d5054', 0.5, 0.4),
    'pump':       ('#8a8e92', 0.4, 0.6),
    'turbine':    ('#6a5a50', 0.45, 0.5),
    'gg':         ('#8c5a46', 0.45, 0.4),
    'valve':      ('#5d6c78', 0.45, 0.3),
    'actuator':   ('#a5a8ab', 0.3, 0.7),
    'line_lox':   ('#7fa6c8', 0.35, 0.3),
    'line_fuel':  ('#c99b52', 0.35, 0.3),
    'line_he':    ('#a2a6aa', 0.35, 0.5),
    'heatshield': ('#3a3734', 0.8, 0.0),
    'gold':       ('#b8964a', 0.35, 0.7),
    'solar':      ('#1f2833', 0.25, 0.2),
    'white_mli':  ('#cfcdc6', 0.6, 0.0),
    'flow_lox':   ('#9cc7ee', 0.3, 0.0),
    'flow_fuel':  ('#f0b552', 0.3, 0.0),
    'flow_hot':   ('#e5603f', 0.3, 0.0),
    'flow_he':    ('#e8e8e8', 0.3, 0.0),
    'plume':      ('#f2dcae', 0.9, 0.0),
    'plume_core': ('#fff4dc', 0.9, 0.0),
    'earth':      ('#1c2530', 0.9, 0.0),
    'atmo':       ('#2c3c50', 0.9, 0.0),
    'highlight':  ('#e0a43a', 0.5, 0.0),
    'ground':     ('#2a2b2d', 0.9, 0.0),
}


class _Mats(dict):
    def __missing__(self, key):
        h, r, m = COLORS[key]
        v = mat('MAT_' + key, h, r, m)
        self[key] = v
        return v


M = _Mats()
