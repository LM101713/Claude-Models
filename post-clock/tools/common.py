"""Assembly transforms, plate layouts and small mesh helpers shared by the tools."""
import glob, os, sys
import numpy as np, trimesh
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import post_clock as P
STL = os.path.join(HERE, "models", "stl")
T, R = trimesh.transformations.translation_matrix, trimesh.transformations.rotation_matrix
COL = {"GREEN": (0x0B, 0x5D, 0x3B), "GOLD": (0xD4, 0xA0, 0x2A), "CREAM": (0xF1, 0xE7, 0xCB), "BLACK": (0x12, 0x12, 0x12)}
DENS = 1.24


def names():
    return sorted(os.path.basename(f)[:-4] for f in glob.glob(STL + "/*.stl"))


def load(n):
    m = trimesh.load(os.path.join(STL, n + ".stl")); m.merge_vertices(); return m


def colour(n):
    return n.split("_")[-1]


def assembly(hour=10, minute=9, hb="5.2", mb="3.4"):
    """part -> 4x4 matrix. World: Z up, clock faces -Y, base on z = 0."""
    y = {}
    y["08"] = 0
    y["09"] = P.BASE_H; y["10"] = y["09"] + P.R1_H; y["11"] = y["10"] + P.BAND_H
    y["07"] = y["11"] + P.R2_H; y["12"] = y["07"] + P.POST_L; y["06"] = y["12"] + P.R3_H
    shell_bottom = y["06"] + P.CAP_H
    zc = shell_bottom + P.HEAD_BOT - P.SHELL_IN                       # dial centre height
    # head frame: x right, y up, z towards the viewer -> world x, z, -y
    H = T([0, 0, zc]) @ R(np.pi / 2, [1, 0, 0])
    zf = P.SHELL_D / 2 - P.GROOVE                             # fascia back plane, so the shell is centred on the column
    F = H @ T([0, 0, zf])
    dial_top = P.LIP_T + P.DIAL_T
    M = {k: T([0, 0, v]) for k, v in y.items()}
    M["01"] = F; M["02"] = F @ T([0, 0, P.LIP_T]); M["03"] = F @ T([0, 0, P.FASCIA_T - P.RING_SINK])
    M["04"] = F @ T([0, 0, P.GROOVE]) @ R(np.pi, [0, 1, 0])
    M["05"] = F @ T([0, 0, P.GROOVE - P.SHELL_D])
    ah, am = -2 * np.pi * ((hour % 12) + minute / 60) / 12, -2 * np.pi * minute / 60
    M["13"] = F @ T([0, 0, dial_top + 5.5]) @ R(ah, [0, 0, 1]); M["14"] = F @ T([0, 0, dial_top + 8.5]) @ R(am, [0, 0, 1])
    out = {}
    M["15"] = T([0, 0, 0])
    for n in names():
        if n[:2] == "16": continue
        if n[:2] == "13" and hb not in n or n[:2] == "14" and mb not in n:
            continue
        out[n] = M[n[:2]]
    return out, dict(dial_centre=zc, total=zc + 121)


# plates: part -> (x, y, rotation about Z in degrees), bed corner at 0,0
H2S_BED, H3C_BED = (340, 320), (330, 320)
H2S = {"04_shell_GREEN": (90, 84, -90), "05_back_cover_GREEN": (90, 234, -90), "06_neck_GREEN": (270, 110, 0), "07_column_GREEN": (270, 210, 0)}
H3C = {"01_fascia_GREEN": (82, 112, 0), "01_fascia_GOLD": (82, 112, 0), "02_dial_CREAM": (222, 82, 0), "02_dial_BLACK": (222, 82, 0),
       "03_bezel_GOLD": (222, 214, 0), "09_ring_base_GOLD": (36, 272, 0), "11_ring_column_foot_GOLD": (88, 272, 0), "12_ring_column_top_GOLD": (136, 272, 0)}
H3C_2 = {"08_base_GREEN": (130, 160, 0), "15_base_plug_GREEN": (252, 130, 0), "10_band_GREEN": (252, 205, 0)}
TEST = {"16_fit_test_GREEN": (150, 160, 0)}
for i, b in enumerate(P.HOUR_BORES):
    H3C[f"13_hour_hand_{b:.1f}_BLACK"] = (302, 40 + 50 * i, 0)
for i, b in enumerate(P.MIN_BORES):
    H3C[f"14_minute_hand_{b:.1f}_BLACK"] = (204 + 18 * i, 190, 0)   # inside the bezel ring


def placed(n, pos):
    m = load(n); m.apply_transform(T([pos[0], pos[1], 0]) @ R(np.radians(pos[2]), [0, 0, 1])); return m


PLATES = {"PLATE_1_H3C_colour": (H3C, H3C_BED), "PLATE_2_H3C_base": (H3C_2, H3C_BED), "PLATE_3_H2S_green": (H2S, H2S_BED), "TEST_FIRST_fit": (TEST, H3C_BED)}
