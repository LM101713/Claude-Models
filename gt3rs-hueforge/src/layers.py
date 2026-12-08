"""Layer plan, tone-to-layer mapping, printability clean-up and filament previews.

Optical model (APPROXIMATE, for previews and for choosing the layer budget only):
each 0.08 mm layer of filament f lets a fraction a_f = 10^(-2 * 0.08 / TD_f) of the light
reflected from below come back up (light crosses the layer twice); the rest is replaced by the
filament's own colour. Blending is done in linear light. HueForge's own model is not published
in this form, so HueForge's preview and a printed test strip are the authority, not this file.
"""
import numpy as np
import cv2
from skimage.morphology import area_opening, area_closing

LAYER = 0.08            # mm
FIRST = 0.20            # mm, first layer (Bambu Studio default)
N_BLACK = 5             # first layer + 4 -> black base top at 0.52 mm
N_GRAY = 8              # 0.60 .. 1.16 mm
N_WHITE = 16            # 1.24 .. 2.44 mm
K_MAX = N_GRAY + N_WHITE
BASE_TOP = FIRST + (N_BLACK - 1) * LAYER

# Community-reported TD values for Bambu Lab PLA Basic (see README "Filament data").
# They are not measured for this design: check them in HueForge's library or with a TD swatch.
TD = {"black": 0.6, "gray": 2.0, "white": 5.0}
# Representative display colours (sRGB 0..1) - NOT measured from filament.
COLOR = {"black": 0.10, "gray": 0.55, "white": 0.94}

# Artwork display tone -> layers above the black base. Chosen from the measured tone
# distribution of the artwork (README "Tone zones"): ~38 % of the car stays bare black (tyres,
# glass, intakes), the body lands in the grey layers, and only the top ~12 % (bonnet/fender
# crowns, headlight chrome, edge highlights) and the horizon light reach the white layers.
ART_KNOTS = [0.085, 0.16, 0.25, 0.33, 0.42, 0.53, 0.63, 0.75, 0.88, 0.96]
K_KNOTS = [0.5, 1.5, 2.5, 4.0, 6.0, 8.5, 12.0, 16.0, 21.0, 24.0]
ART_BLACK_MAX = ART_KNOTS[0]
ART_GRAY_MAX = ART_KNOTS[5]


def lin(s):
    s = np.asarray(s, np.float64)
    return np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4)


def srgb(l):
    l = np.clip(np.asarray(l, np.float64), 0, 1)
    return np.where(l <= 0.0031308, 12.92 * l, 1.055 * l ** (1 / 2.4) - 0.055)


def layer_top(k):
    """Top z (mm) of a pixel carrying k layers above the black base."""
    return BASE_TOP + np.asarray(k) * LAYER


def filament_of_layer(i):
    """i = 1.. layers above the base."""
    return "gray" if i <= N_GRAY else "white"


def simulate_ramp():
    """Simulated display tone (sRGB) for k = 0..K_MAX layers above the base."""
    r = lin(COLOR["black"])
    out = [float(srgb(r))]
    for i in range(1, K_MAX + 1):
        f = filament_of_layer(i)
        a = 10 ** (-2 * LAYER / TD[f])
        r = lin(COLOR[f]) + (r - lin(COLOR[f])) * a
        out.append(float(srgb(r)))
    return np.array(out)


def Lstar(s):
    y = lin(s)
    return np.where(y > 216 / 24389, 116 * np.cbrt(y) - 16, y * 24389 / 27)


def art_to_layers(art):
    """Map artwork display tones to whole layer counts (0 = bare black base)."""
    kf = np.interp(art, ART_KNOTS, K_KNOTS, left=0.0, right=float(K_MAX))
    k = np.clip(np.floor(kf + 0.5), 0, K_MAX).astype(np.int16)
    k[art <= ART_BLACK_MAX] = 0
    k[(art > ART_BLACK_MAX) & (k < 1)] = 1
    g = (art > ART_BLACK_MAX) & (art <= ART_GRAY_MAX)
    k[g] = np.clip(k[g], 1, N_GRAY)
    w = art > ART_GRAY_MAX
    k[w] = np.maximum(k[w], N_GRAY + 1)
    return k


def printability_cleanup(k, px_mm, min_feature_mm=0.4, min_area_mm2=0.25):
    """Remove features a 0.4 mm nozzle cannot lay down.
    - islands/pits (at any layer level) smaller than min_area_mm2 -> merged into surroundings
    - raised/sunken lines thinner than ~min_feature_mm -> opened/closed away
    Returns cleaned k and a stats dict."""
    area_px = int(round(min_area_mm2 / px_mm ** 2))
    r = max(1, int(round(min_feature_mm / px_mm / 2)) - 1)   # 0.1 mm/px -> 3x3 (0.3 mm)
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    k8 = k.astype(np.uint8)
    c = area_opening(k8, area_px)
    c = area_closing(c, area_px)
    c = cv2.morphologyEx(c, cv2.MORPH_OPEN, ker)
    c = cv2.morphologyEx(c, cv2.MORPH_CLOSE, ker)
    # a second, light area pass removes specks the morphology left behind
    c = area_closing(area_opening(c, area_px), area_px)
    changed = c != k8
    stats = {
        "area_threshold_px": area_px, "line_kernel_px": 2 * r + 1,
        "pixels_changed_pct": round(100 * float(changed.mean()), 2),
        "mean_abs_layer_change_where_changed": round(float(np.abs(c.astype(int) - k8)[changed].mean()), 2)
        if changed.any() else 0.0,
    }
    return c.astype(np.int16), stats


def preview_sim(k):
    return simulate_ramp()[k]


def preview_zones(k):
    """Hard three-colour map: which filament is the top surface of each pixel."""
    out = np.full(k.shape, COLOR["black"])
    out[(k >= 1) & (k <= N_GRAY)] = COLOR["gray"]
    out[k > N_GRAY] = COLOR["white"]
    return out


def swap_table():
    rows = [("Black", 1, N_BLACK, 0.0, BASE_TOP)]
    g0 = N_BLACK + 1
    rows.append(("Grey", g0, g0 + N_GRAY - 1, BASE_TOP, BASE_TOP + N_GRAY * LAYER))
    w0 = g0 + N_GRAY
    rows.append(("White", w0, w0 + N_WHITE - 1, BASE_TOP + N_GRAY * LAYER, BASE_TOP + K_MAX * LAYER))
    return rows


SWAP_COLORS = {"Grey": "#8C8C8C", "White": "#F2F2F2"}


def bambu_swaps():
    """[(print_z, filament_number, colour)] for the grey and white swaps (filaments 2 and 3)."""
    g_z = BASE_TOP + LAYER
    w_z = BASE_TOP + (N_GRAY + 1) * LAYER
    return [(round(g_z, 2), 2, SWAP_COLORS["Grey"]), (round(w_z, 2), 3, SWAP_COLORS["White"])]
