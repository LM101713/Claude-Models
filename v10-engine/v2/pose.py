"""v2/pose.py - where every moving part is at a crank angle. 4 x 4 matrices, local -> engine frame.

    rod(c, phi)      rod local frame (big end at the origin, small end +Z)
    piston(c, phi)   piston local frame (wrist pin at the origin, crown +Z, lug +Y)
    crank(phi)       the whole crank, whose parts are exported in the ENGINE frame at crank angle 0
"""
import math

import numpy as np

from spec import C, CRANK_DX, R, ROD_L, rod_x


def rot_x(deg):
    """Turn about X so a point at crank angle psi (from +Z towards +Y) goes to psi + deg."""
    a = math.radians(-deg)
    m = np.eye(4)
    m[1:3, 1:3] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]
    return m


def rot_z180():
    return np.diag([-1.0, -1.0, 1.0, 1.0])


def shift(x=0.0, y=0.0, z=0.0):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def polar(r, deg):
    a = math.radians(deg)
    return r * math.sin(a), r * math.cos(a)


def slider(c, phi):
    """(crankpin angle, wrist-pin distance along the bore, rod angle), all in engine crank-angle convention."""
    psi = C.bank_angle(C.cyl_bank(c))
    pin = C.PIN_ANGLE[c] + phi
    b = math.radians(pin - psi)
    s = R * math.cos(b) + math.sqrt(ROD_L ** 2 - (R * math.sin(b)) ** 2)
    g = math.degrees(math.atan2(-R * math.sin(b), s - R * math.cos(b)))
    return pin, s, psi + g


def rod(c, phi):
    """All 8 rod + piston sets are the same part, so on bank A the rod is turned round (its flute side looks to the
    rear). Either way the flat side with the stop lip faces the other rod of its crankpin."""
    pin, _, ang = slider(c, phi)
    y, z = polar(R, pin)
    m = shift(rod_x(c) + CRANK_DX, y, z) @ rot_x(ang)
    return m @ rot_z180() if C.cyl_bank(c) == "A" else m


def piston(c, phi):
    _, s, _ = slider(c, phi)
    bank = C.cyl_bank(c)
    psi = C.bank_angle(bank)
    y, z = polar(s, psi)
    m = shift(rod_x(c), y, z) @ rot_x(psi)
    return m @ rot_z180() if bank == "B" else m


def crank(phi):
    return rot_x(phi)


def bank(b):
    """Bank-local (x along the crank, y' to the valley, z' along the bore) -> engine, as cad/block.to_bank."""
    m = rot_x(C.bank_angle(b))
    return m @ rot_z180() if b == "B" else m
