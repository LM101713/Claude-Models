"""Hard points and suspension / steering kinematics.

Each corner is a double wishbone whose four pivot axes are all parallel to X, so it is a
planar four-bar in the YZ plane. Steering is a parallelogram bellcrank pair with tie rods
to the knuckles; servo -> left bellcrank by a link. All poses are solved numerically.
"""

import math

import numpy as np

from . import geo as G
from . import params as K

CORNERS = ("FL", "FR", "RL", "RR")


def gb_to_world(front):
    return G.T(K.XF, 0, K.Z_AX) @ G.Rz(180) if front else G.T(K.XR, 0, K.Z_AX)


def wheel_frame_left(front):
    """Wheel frame (x fwd, y outward, z up, origin = wheel centre) -> world, left side, camber only."""
    if front:
        return G.T(K.XF, K.YW, K.Z_AX) @ G.Rx(K.CAMBER_F)
    return G.T(K.XR, K.YW, K.Z_AX) @ G.Rx(K.CAMBER_R)


def kingpin_dir_wf():
    c = math.radians(K.CASTER)
    return np.array([-math.sin(c), 0.0, math.cos(c)])


def side_M(corner):
    """Map from the left-side design of a corner to the corner itself (mirror for right)."""
    return G.MIRROR_Y if corner[1] == "R" else np.eye(4)


class Corner:
    def __init__(self, name):
        self.name = name
        self.front = name[0] == "F"
        self.left = name[1] == "L"
        S = side_M(name)
        Mw = wheel_frame_left(self.front)
        Mf = wheel_frame_left(True)
        # outer pivots: identical in world for front and rear (rear arms are Rz180 copies)
        C = G.P(Mf, (0, K.UPR_PIV_Y, -K.UPR_PIV_Z))
        D = G.P(Mf, (0, K.UPR_PIV_Y, +K.UPR_PIV_Z))
        x = K.XF if self.front else K.XR
        C[0] = D[0] = x
        A = np.array([x, K.Y_LI, K.Z_LI])
        B = np.array([x, K.Y_UI, D[2]])
        W = np.array([x, K.YW, K.Z_AX])
        self.Mw_left = Mw
        self.Mw = S @ Mw                  # left-handed for right corners (used only for points)
        self.A, self.B, self.C, self.D, self.W = (G.P(S, p) for p in (A, B, C, D, W))
        self.x = x
        self.La = float(np.linalg.norm((self.C - self.A)[1:]))
        self.Lb = float(np.linalg.norm((self.D - self.B)[1:]))
        self.Lc = float(np.linalg.norm((self.D - self.C)[1:]))
        # kingpin
        self.K0 = G.P(self.Mw, (0, K.KP_Y, 0))
        kd = G.V(Mw, kingpin_dir_wf())
        self.kdir = G.V(S, kd)
        # spin axis (outward) incl. toe for the rear
        spin = np.array([0.0, 1.0, 0.0])
        if not self.front:
            spin = G.V(G.Rz(-K.TOE_R), spin)
        self.spin = G.V(S, G.V(Mw, spin))
        # shock
        gx = K.XF - K.SHOCK_X if self.front else K.XR + K.SHOCK_X
        ylo, zlo = K.SHOCK_LO
        zup = zlo + math.sqrt(K.SHOCK_STATIC ** 2 - (ylo - K.SHOCK_UP_Y) ** 2)
        self.shock_lo = G.P(S, (gx, ylo, zlo))
        self.shock_up = G.P(S, (gx, K.SHOCK_UP_Y, zup))
        # hub frame: wheel frame plus rear toe (bearing axis = local y)
        self.Mh_left = Mw if self.front else Mw @ G.Rz(-K.TOE_R)
        self.Mh = S @ self.Mh_left
        # CVD joints
        self.cvd_in = G.P(S, (x, sum(K.OUTDRIVE_Y) / 2 + 2.0, K.Z_AX))
        self.cvd_out = G.P(self.Mh, (0, K.KP_Y, 0))
        # steering
        if self.front:
            self.kn_ball = G.P(self.Mw, K.KN_ARM)

    # ---------------------------------------------------------------- four-bar
    def _rot_yz(self, p, centre, a):
        c, s = math.cos(a), math.sin(a)
        dy, dz = p[1] - centre[1], p[2] - centre[2]
        return np.array([p[0], centre[1] + c * dy - s * dz, centre[2] + s * dy + c * dz])

    def solve(self, alpha_deg):
        """Lower arm rotated alpha (deg, about +X through A). Returns dict of transforms."""
        a = math.radians(alpha_deg)
        C2 = self._rot_yz(self.C, self.A, a)
        # D2: |D2-B| = Lb, |D2-C2| = Lc ; pick the branch nearest the static D
        p0, r0, p1, r1 = self.B[1:], self.Lb, C2[1:], self.Lc
        d = float(np.linalg.norm(p1 - p0))
        aa = (r0 ** 2 - r1 ** 2 + d ** 2) / (2 * d)
        h = math.sqrt(max(r0 ** 2 - aa ** 2, 0.0))
        m = p0 + aa * (p1 - p0) / d
        perp = np.array([-(p1 - p0)[1], (p1 - p0)[0]]) / d
        cands = [m + h * perp, m - h * perp]
        D2yz = min(cands, key=lambda q: np.linalg.norm(q - self.D[1:]))
        D2 = np.array([self.x, D2yz[0], D2yz[1]])
        beta = math.atan2((D2 - self.B)[2], (D2 - self.B)[1]) - math.atan2((self.D - self.B)[2], (self.D - self.B)[1])
        th = math.atan2((D2 - C2)[2], (D2 - C2)[1]) - math.atan2((self.D - self.C)[2], (self.D - self.C)[1])
        M_la = G.Raxis((1, 0, 0), alpha_deg, self.A)
        M_ua = G.Raxis((1, 0, 0), math.degrees(beta), self.B)
        M_up = G.T(*(C2 - self.C)) @ G.Raxis((1, 0, 0), math.degrees(th), self.C)
        return dict(LA=M_la, UA=M_ua, UP=M_up, beta=math.degrees(beta), theta=math.degrees(th))

    def travel(self, alpha_deg):
        s = self.solve(alpha_deg)
        return G.P(s["UP"], self.W)[2] - self.W[2]

    def alpha_for(self, dz):
        lo, hi = -25.0, 25.0
        sgn = 1.0 if self.travel(1.0) > 0 else -1.0
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if (self.travel(mid) - dz) * sgn > 0:
                hi = mid
            else:
                lo = mid
        return 0.5 * (lo + hi)

    def camber(self, M_wheel):
        """Camber (deg, negative = top inward) of the spin axis after M_wheel."""
        s = G.V(M_wheel, self.spin)
        return -math.degrees(math.atan2(s[2], abs(s[1])))

    def toe(self, M_wheel):
        """Toe (deg, positive = toe-in) of the wheel after M_wheel."""
        s = G.V(M_wheel, self.spin)
        out = 1.0 if self.left else -1.0
        # heading = spin x z (left: +y x z = +x), sign-corrected for the right side
        hd = np.cross(s, np.array([0, 0, 1.0])) * out
        ang = math.degrees(math.atan2(hd[1], hd[0]))
        return -ang if self.left else ang


def build_corners():
    return {c: Corner(c) for c in CORNERS}


# ---------------------------------------------------------------- steering linkage (world, left)
def bc_points(left=True):
    s = 1.0 if left else -1.0
    piv = np.array([K.BC_PIVOT[0], s * K.BC_PIVOT[1], K.BC_Z[0]])
    return piv


def steer_geometry(corners):
    """Static positions of every steering ball (world)."""
    g = {}
    for side, s in (("L", 1.0), ("R", -1.0)):
        g["piv_" + side] = np.array([K.BC_PIVOT[0], s * K.BC_PIVOT[1], 0.0])
        zt = K.BC_Z[0] - 5.5          # the stud's seat is the bellcrank underside; KN_ARM z sets the rod's slope (TR_DZ)
        g["tr_" + side] = np.array([K.TR_ARM[0], s * K.TR_ARM[1], zt])
        g["dl_" + side] = np.array([K.DL_ARM[0], s * K.DL_ARM[1], K.BC_Z[1]])
    # servo link: horn (pointing forward) -> ball on the middle of the drag link, so it runs across the car
    g["sv_L"] = np.array([K.DL_BALL[0], K.DL_BALL[1], K.BC_Z[1] + 0.2 + K.DL_BOSS_T + 5.5])
    out_x = K.SERVO_POS[0] + K.SERVO[0] - K.SERVO_OUT_FROM_END
    g["servo_out"] = np.array([out_x, K.SERVO_POS[1], K.SERVO_Z0 + K.SERVO[2] + K.SERVO_SPLINE_H])
    g["horn_ball"] = np.array([out_x + K.HORN_R, K.SERVO_POS[1], g["servo_out"][2] + K.HORN_BALL_DZ])
    g["L_tr"] = {side: float(np.linalg.norm(corners["F" + side].kn_ball - g["tr_" + side])) for side in "LR"}
    g["L_sv"] = float(np.linalg.norm(g["sv_L"] - g["horn_ball"]))
    return g


def _bisect(f, lo, hi, n=80):
    flo = f(lo)
    for _ in range(n):
        mid = 0.5 * (lo + hi)
        fm = f(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return 0.5 * (lo + hi)


def knuckle_angle(corner, M_up, ball_tr_world, L):
    """Steer angle delta (deg) of the knuckle such that the tie rod keeps length L."""
    K0 = G.P(M_up, corner.K0)
    kd = G.V(M_up, corner.kdir)

    def f(d):
        M = G.Raxis(kd, d, K0) @ M_up
        return float(np.linalg.norm(G.P(M, corner.kn_ball) - ball_tr_world)) - L

    # the solution near zero
    best = None
    for lo, hi in ((-40.0, 0.0), (0.0, 40.0)):
        if f(lo) * f(hi) <= 0:
            r = _bisect(f, lo, hi)
            if best is None or abs(r) < abs(best):
                best = r
    if best is None:
        best = min(np.linspace(-40, 40, 801), key=lambda d: abs(f(d)))
    return float(best)


def pose(corners, travel=None, phi=0.0):
    """Body transforms for a pose. travel: dict corner->dz ; phi: bellcrank rotation (deg, +CCW)."""
    travel = travel or {}
    g = steer_geometry(corners)
    B = {"CHASSIS": np.eye(4)}
    info = {}
    for c in CORNERS:
        cr = corners[c]
        dz = travel.get(c, 0.0)
        a = cr.alpha_for(dz) if abs(dz) > 1e-9 else 0.0
        s = cr.solve(a)
        B["LA_" + c], B["UA_" + c], B["UP_" + c] = s["LA"], s["UA"], s["UP"]
        info[c] = dict(alpha=a, beta=s["beta"], theta=s["theta"])
    for side in "LR":
        piv = g["piv_" + side]
        B["BC_" + side] = G.Raxis((0, 0, 1), phi, piv)
    # drag link: pure translation (parallelogram)
    B["DL"] = G.T(*(G.P(B["BC_L"], g["dl_L"]) - g["dl_L"]))
    for side in "LR":
        c = "F" + side
        cr = corners[c]
        tr = G.P(B["BC_" + side], g["tr_" + side])
        d = knuckle_angle(cr, B["UP_" + c], tr, g["L_tr"][side])
        K0 = G.P(B["UP_" + c], cr.K0)
        kd = G.V(B["UP_" + c], cr.kdir)
        B["KN_" + c] = G.Raxis(kd, d, K0) @ B["UP_" + c]
        info[c]["delta"] = d
    for c in ("RL", "RR"):
        B["KN_" + c] = B["UP_" + c]
    # servo horn angle from the servo link
    sv = G.P(B["DL"], g["sv_L"])
    out = g["servo_out"]

    def f(psi):
        return float(np.linalg.norm(G.P(G.Raxis((0, 0, 1), psi, out), g["horn_ball"]) - sv)) - g["L_sv"]

    psi = _bisect(f, -60, 60) if f(-60) * f(60) <= 0 else 0.0
    B["HORN"] = G.Raxis((0, 0, 1), psi, out)
    info["psi"] = psi
    for c in CORNERS:
        Mwh = B["KN_" + c]
        info[c]["camber"] = corners[c].camber(Mwh)
        info[c]["toe"] = corners[c].toe(Mwh)
        info[c]["wheel_z"] = G.P(Mwh, corners[c].W)[2]
        info[c]["track_y"] = G.P(Mwh, corners[c].W)[1]
    return B, info


def transmission(corners, B, side):
    """Angle (deg) between the tie rod and the knuckle steering arm, seen along the kingpin. 0 or 180 = toggle."""
    g = steer_geometry(corners)
    cr = corners["F" + side]
    tr = G.P(B["BC_" + side], g["tr_" + side])
    kb = G.P(B["KN_F" + side], cr.kn_ball)
    K0 = G.P(B["UP_F" + side], cr.K0)
    kd = G.V(B["UP_F" + side], cr.kdir)
    arm = (kb - K0) - np.dot(kb - K0, kd) * kd
    rod = (tr - kb) - np.dot(tr - kb, kd) * kd
    c = float(np.dot(arm, rod) / np.linalg.norm(arm) / np.linalg.norm(rod))
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def phi_for_steer(corners, delta, side="FL", travel=None):
    """Bellcrank angle that puts knuckle `side` at `delta` (deg, +CCW from above)."""

    def f(phi):
        _, info = pose(corners, travel=travel, phi=phi)
        return info[side]["delta"] - delta

    return _bisect(f, -60, 60)
