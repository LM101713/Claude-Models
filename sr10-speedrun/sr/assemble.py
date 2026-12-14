"""Module 5: build the whole car and place every part at its assembled 3D position.

`build_car()` runs every module once. `place(car, corners, pose)` returns a flat list of world-space
`Item`s for one kinematic pose, so the assembly can be inspected, checked and exported.
"""

from dataclasses import dataclass, field

import numpy as np

from . import geo as G
from . import hardware, kin, m1_chassis, m2_suspension, m3_drivetrain, m4_aero
from . import params as K
from .reg import Car


@dataclass
class Pose:
    name: str
    travel: dict = field(default_factory=dict)    # corner -> wheel travel (mm, + = bump)
    steer: float = 0.0                            # inside-wheel steer angle (deg, + = left)
    pinion: str = hardware.STATIC_PINION
    note: str = ""


@dataclass
class Item:
    name: str
    kind: str          # part | hw | two | fast
    shape: object      # Manifold, world, posed
    kit: str           # '|' separated tokens; '' = may touch nothing
    body: str
    key: str = ""      # printed-part key, hardware BOM key or fastener size
    color: str = ""
    moving: bool = False
    pinion_dep: bool = False


ALL = {c: 1.0 for c in kin.CORNERS}


def poses():
    b, d = K.BUMP, -K.DROOP
    s = K.STEER_MAX
    return [
        Pose("static", note="ride height, wheels straight, 24T pinion"),
        Pose("bump +%g (all)" % b, {c: b for c in kin.CORNERS}),
        Pose("droop %g (all)" % d, {c: d for c in kin.CORNERS}),
        Pose("full lock left", steer=s),
        Pose("full lock right", steer=-s),
        Pose("lock left + bump", {c: b for c in kin.CORNERS}, s),
        Pose("lock left + droop", {c: d for c in kin.CORNERS}, s),
        Pose("lock right + bump", {c: b for c in kin.CORNERS}, -s),
        Pose("lock right + droop", {c: d for c in kin.CORNERS}, -s),
        Pose("roll right, lock left", {"FL": d, "RL": d, "FR": b, "RR": b}, s, note="left wheels droop, right wheels bump"),
        Pose("roll left, lock right", {"FL": b, "RL": b, "FR": d, "RR": d}, -s),
        Pose("pinion 16T (slot min)", pinion="16T 32P (min slot)"),
        Pose("pinion 28T (slot max)", pinion="28T Mod0.8 (max slot)"),
    ]


def build_car(pinion=hardware.STATIC_PINION):
    corners = kin.build_corners()
    car = Car()
    m1_chassis.build(car)
    m2_suspension.build(car, corners)
    m3_drivetrain.build(car)
    m4_aero.build(car)
    hardware.build(car, corners, pinion)
    return car, corners


def body_transforms(corners, pose):
    phi = 0.0
    if abs(pose.steer) > 1e-9:
        side = "FL" if pose.steer > 0 else "FR"
        phi = kin.phi_for_steer(corners, pose.steer, side, travel=pose.travel)
    B, info = kin.pose(corners, travel=pose.travel, phi=phi)
    info["phi"] = phi
    return B, info


_PINION_WORDS = ("3650 motor", "Pinion", "Motor to mount")


def _pdep(name):
    return any(w in name for w in _PINION_WORDS)


def place(car, corners, pose, B=None):
    """World items for one pose. Pinion configs are swapped by rebuilding only the motor-side hardware."""
    if B is None:
        B, _ = body_transforms(corners, pose)
    I4 = np.eye(4)
    items = []
    for p in car.parts.values():
        for inst in p.instances:
            M = B.get(inst.body, I4) @ inst.M
            items.append(Item(inst.name, "part", G.xf(p.shape, M), "", inst.body, p.key, p.material,
                              moving=inst.body != "CHASSIS"))
    hw_list, fast_list = car.hw, car.fast
    if pose.pinion != hardware.STATIC_PINION:
        tmp = Car()
        hardware.motor_screws(tmp, pose.pinion)
        rear = hardware.gb_hw(False, pose.pinion)
        hw_list = [h for h in car.hw if not _pdep(h.name)] + [h for h in rear if _pdep(h.name)]
        fast_list = [f for f in car.fast if not _pdep(f.name)] + tmp.fast
    for h in hw_list:
        M = B.get(h.body, I4)
        items.append(Item(h.name, "hw", G.xf(h.shape, M), h.kit, h.body, h.bom, h.color,
                          moving=h.body != "CHASSIS", pinion_dep=_pdep(h.name)))
    for t in car.two:
        a = G.P(B.get(t.a_body, I4), t.a_pt)
        b = G.P(B.get(t.b_body, I4), t.b_pt)
        items.append(Item(t.name, "two", t.build(a, b), t.kit, t.a_body + "/" + t.b_body, t.bom, t.color,
                          moving=True))
    for f in fast_list:
        M = B.get(f.body, I4)
        items.append(Item(f"{f.name} (M{f.size[1:]}x{f.length})", "fast", f.solid(M), f.kit, f.body, f.size, "screw",
                          moving=f.body != "CHASSIS", pinion_dep=_pdep(f.name)))
    return items
