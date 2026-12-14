"""Registries: printed parts, purchased envelopes, fasteners, holes.

Every printed part is modelled once in a *design frame* (the world position of its first
instance) and placed by 4x4 matrices. Purchased parts are envelopes (exact outer size,
simplified inside). Fasteners are modelled at their chosen standard length so the
collision check also proves every screw passes through aligned holes.
"""

from dataclasses import dataclass, field

import numpy as np

from . import geo as G
from .params import FAST, INSERT_HOLE, INSERT_L, INSERT_MIN_ENGAGE, NUT_MAX_PROTRUDE, NUT_MIN_PROTRUDE


@dataclass
class Hole:
    size: str            # "M3" / "M4"
    p: tuple             # a point on the axis, design frame
    d: tuple             # unit axis direction
    L: float             # length along d over which the wall is checked
    label: str = ""
    p2: tuple = None     # slot: second end point of the axis (same plane), None for a round hole


@dataclass
class Inst:
    name: str
    M: np.ndarray        # design frame -> world (static pose)
    body: str            # rigid body that carries it in the kinematic poses


@dataclass
class Part:
    key: str
    name: str
    module: int
    material: str
    shape: object                    # Manifold in the design frame
    holes: list
    print_M: np.ndarray              # rotation: design frame -> print orientation (face down)
    print_face: str
    instances: list
    notes: str = ""

    @property
    def qty(self):
        return len(self.instances)


@dataclass
class Hw:
    """Purchased envelope, world static, rigidly attached to `body`."""
    name: str
    shape: object
    body: str
    kit: str          # items in the same kit are allowed to touch/overlap (gear mesh, shaft in bearing)
    bom: str = ""     # BOM line key ('' = not listed separately)
    color: str = "steel"


@dataclass
class TwoPoint:
    """Purchased item spanning two bodies (shock, tie rod, CVD): rebuilt per pose."""
    name: str
    a_body: str
    a_pt: np.ndarray
    b_body: str
    b_pt: np.ndarray
    build: object     # f(a_world, b_world) -> Manifold
    kit: str
    bom: str = ""
    color: str = "steel"


@dataclass
class Fastener:
    name: str
    size: str
    head: np.ndarray          # world point where the head bears (static)
    axis: np.ndarray          # unit vector from head into the joint
    grip: float               # head bearing face -> nut bearing face
    body: str
    joint: str
    nut: str = "nylock"       # nylock | captive (nylock in a hex pocket) | thread (into a bought part) | insert (heat-set)
    engage: tuple = (4.0, 6.0)  # thread: allowed engagement past the grip
    max_protrude: float = NUT_MAX_PROTRUDE
    kit: str = ""             # purchased kit it may touch (e.g. motor screws in the motor)
    nut_ref: np.ndarray = None  # captive nut: direction of a hex corner (world), matches its pocket
    length: int = 0
    protrude: float = 0.0
    ok: bool = True
    msg: str = ""

    def choose(self):
        f = FAST[self.size]
        if self.nut == "thread":           # screws into a threaded part (motor face): 4-6 mm engagement
            lo, hi = self.grip + self.engage[0], self.grip + self.engage[1]
            cands = [L for L in f["lens"] if lo - 1e-6 <= L <= hi + 1e-6]
            self.length = cands[0] if cands else f["lens"][-1]
            self.ok = bool(cands)
            self.protrude = self.length - self.grip
            self.msg = "" if cands else f"no stocked length gives {self.engage[0]:.0f}-{self.engage[1]:.0f} mm engagement past {self.grip:.1f}"
            return self
        if self.nut == "insert":           # grip = head face -> far end of the 5.7 mm insert
            need = self.grip - (INSERT_L - INSERT_MIN_ENGAGE)
            cands = [L for L in f["lens"] if L >= need - 1e-6]
            self.length = cands[0] if cands else f["lens"][-1]
            self.protrude = self.length - self.grip          # negative: tip stops short of the insert's far end
            self.ok = bool(cands) and self.protrude <= self.max_protrude + 1e-6
            self.msg = "" if self.ok else f"no stocked length engages the insert past {self.grip:.1f}"
            return self
        need = self.grip + f["nut_h"] + NUT_MIN_PROTRUDE
        for L in f["lens"]:
            if L >= need - 1e-6:
                self.length = L
                break
        else:
            self.length = f["lens"][-1]
            self.ok = False
            self.msg = f"needs {need:.1f} mm, longer than the longest stocked {self.size}"
        self.protrude = self.length - self.grip - f["nut_h"]
        if self.protrude > self.max_protrude + 1e-6:
            self.ok = False
            self.msg = f"protrudes {self.protrude:.1f} mm past the nut (limit {self.max_protrude:.1f})"
        return self

    def solid(self, M=np.eye(4)):
        f = FAST[self.size]
        h = G.P(M, self.head)
        a = G.V(M, self.axis)
        a = a / np.linalg.norm(a)
        head = G.cyl(h - a * f["head_h"], h, f["head_d"] / 2, 32)
        shank = G.cyl(h, h + a * self.length, f["d"] / 2 - 0.05, 24)
        if self.nut == "thread":
            return G.union([head, shank])
        if self.nut == "insert":
            i0 = h + a * (self.grip - INSERT_L)
            ins = G.cyl(i0, i0 + a * INSERT_L, INSERT_HOLE / 2 - 0.02, 24) - G.cyl(i0 - a, i0 + a * (INSERT_L + 1), 1.5, 16)
            return G.union([head, shank, ins])
        n0 = h + a * self.grip
        ref = None if self.nut_ref is None else G.V(M, self.nut_ref)
        nut = G.hexprism(n0, n0 + a * f["nut_h"], f["nut_af"], ref=ref) - G.cyl(n0 - a, n0 + a * (f["nut_h"] + 1), f["d"] / 2 - 0.04, 24)
        return G.union([head, shank, nut])


@dataclass
class Car:
    parts: dict = field(default_factory=dict)
    hw: list = field(default_factory=list)
    two: list = field(default_factory=list)
    fast: list = field(default_factory=list)
    keepout: list = field(default_factory=list)   # (name, shape, body, allowed_kit)
    data: dict = field(default_factory=dict)      # derived numbers for reports

    def add_part(self, p):
        assert p.key not in self.parts, p.key
        self.parts[p.key] = p
        return p

    def add_fast(self, name, size, head, axis, grip, body, joint, nut="nylock", max_protrude=None, kit="", nut_ref=None,
                 engage=(4.0, 6.0)):
        f = Fastener(name, size, np.asarray(head, float), np.asarray(axis, float) / np.linalg.norm(axis), float(grip),
                     body, joint, nut, engage, NUT_MAX_PROTRUDE if max_protrude is None else max_protrude, kit,
                     None if nut_ref is None else np.asarray(nut_ref, float))
        f.choose()
        self.fast.append(f)
        return f
