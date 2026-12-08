"""Car layer: cut-out, de-branding, red-to-grey conversion, texture removal.

All coordinates are in "crop coords" (reference pixels after removing the canvas frame).
"""
import numpy as np
import cv2
from skimage.morphology import area_opening, area_closing
from common import FRAME_CROP, S, guided

AREA_PX = 160      # ~0.58 mm^2 at the final 0.06 mm/px working scale

# Hand-traced outline of the car (clockwise from the front splitter tip).
CAR_POLY = [
    (30, 742), (26, 725), (38, 700), (45, 640), (49, 590), (57, 553), (77, 524), (100, 503),
    (108, 470), (118, 440), (135, 418), (158, 403), (185, 394), (230, 387), (280, 382),
    (330, 376), (380, 369), (408, 361), (414, 350), (420, 340), (432, 334), (445, 332), (470, 339),
    (480, 347), (500, 326), (540, 296), (590, 266), (640, 249), (700, 238), (780, 231),
    (860, 229), (940, 229), (1000, 234), (1040, 240), (1080, 250), (1110, 261), (1125, 259),
    (1250, 255), (1415, 249), (1467, 245), (1468, 262), (1463, 300), (1457, 321), (1412, 330),
    (1407, 308), (1252, 293), (1246, 305), (1241, 370), (1265, 384), (1300, 397), (1340, 417),
    (1370, 440), (1393, 468), (1403, 500), (1406, 540), (1417, 546), (1418, 600), (1418, 645),
    (1414, 656), (1404, 670), (1400, 685), (1395, 700), (1385, 722), (1350, 741), (1300, 737), (1272, 716), (1250, 706),
    (1200, 709), (1050, 713), (1030, 726), (1015, 742), (982, 766), (930, 774), (880, 767),
    (852, 750), (845, 760), (700, 764), (500, 765), (300, 760), (150, 755), (55, 748),
]
# Sky seen between the wing's underside, its strut and the rear quarter-window frame.
WING_GAP = [(1140, 285), (1208, 289), (1210, 352), (1192, 336), (1160, 306)]

# Brand marks removed from the artwork (MakerWorld trademark rules; see README).
CREST_ELLIPSE = ((345, 492), (26, 18))            # centre, half-axes (crop px)
# "GT3RS" side decal and its red bar (a slanted band on the door/sill).
DECAL_POLY = [(1036, 590), (1100, 580), (1200, 568), (1245, 559), (1296, 564), (1296, 612),
              (1150, 634), (1036, 649)]


def load_crop(ref_path):
    im = cv2.imread(str(ref_path), cv2.IMREAD_COLOR)
    if im is None:
        raise FileNotFoundError(ref_path)
    x0, y0, x1, y1 = FRAME_CROP
    return im[y0:y1, x0:x1].copy()                # BGR uint8


def car_mask(h, w, scale=1):
    m = np.zeros((h, w), np.uint8)
    sh = 4                                        # sub-pixel precision for anti-aliasing
    poly = (np.array(CAR_POLY, np.float64) * scale * (1 << sh)).astype(np.int32)
    gap = (np.array(WING_GAP, np.float64) * scale * (1 << sh)).astype(np.int32)
    cv2.fillPoly(m, [poly], 255, cv2.LINE_AA, shift=sh)
    cv2.fillPoly(m, [gap], 0, cv2.LINE_AA, shift=sh)
    return m.astype(np.float32) / 255.0


def debrand_mask(bgr):
    h, w = bgr.shape[:2]
    m = np.zeros((h, w), np.uint8)
    (cx, cy), (ax, ay) = CREST_ELLIPSE
    cv2.ellipse(m, (cx, cy), (ax, ay), 0, 0, 360, 255, -1)
    cv2.fillPoly(m, [np.array(DECAL_POLY, np.int32)], 255)
    return m


def laplace_fill(img, mask, iters=3000):
    """Fill masked pixels with the smoothest surface that meets the surrounding paint
    (Laplace equation, Jacobi iterations). Boundary values are pre-blurred so the source's
    canvas texture does not streak into the patch."""
    ys, xs = np.nonzero(mask)
    y0, y1, x0, x1 = ys.min() - 8, ys.max() + 9, xs.min() - 8, xs.max() + 9
    sub = cv2.GaussianBlur(img[y0:y1, x0:x1], (0, 0), 2.5)
    m = mask[y0:y1, x0:x1]
    u = cv2.inpaint(np.clip(sub, 0, 255).astype(np.uint8), m.astype(np.uint8) * 255, 5,
                    cv2.INPAINT_TELEA).astype(np.float32)
    inside = m[..., None] if u.ndim == 3 else m
    for _ in range(iters):
        avg = 0.25 * (np.roll(u, 1, 0) + np.roll(u, -1, 0) + np.roll(u, 1, 1) + np.roll(u, -1, 1))
        u = np.where(inside, avg, u)
    out = img.copy()
    out[y0:y1, x0:x1] = np.where(inside, u, out[y0:y1, x0:x1])
    return out


# The door shut-line runs through the decal: redrawn after the fill (crop coords).
SHUT_LINE = [(1212, 556), (1207, 585), (1199, 604), (1188, 622), (1176, 635), (1166, 641)]


def build_car(ref_path):
    """Return (lum, alpha) at working scale S, in crop coords * S, both float32 0..1."""
    bgr = load_crop(ref_path)
    h, w = bgr.shape[:2]

    # 1. Remove the crest and the side decal (inpaint from the surrounding paint).
    dm = debrand_mask(bgr)
    crest = dm.copy()
    cv2.fillPoly(crest, [np.array(DECAL_POLY, np.int32)], 0)
    clean = cv2.inpaint(bgr, crest, 9, cv2.INPAINT_TELEA)
    decal = (dm > 0) & (crest == 0)
    clean = laplace_fill(clean.astype(np.float32), decal)
    line = np.zeros(decal.shape, np.uint8)
    cv2.polylines(line, [np.array(SHUT_LINE, np.int32) * 4], False, 255, 4, cv2.LINE_AA, shift=2)
    lf = cv2.GaussianBlur(line.astype(np.float32) / 255, (0, 0), 0.5)[..., None] * 0.6
    clean = clean * (1 - lf) + 170.0 * lf
    # Soften the seam between the rebuilt band and the original paint.
    blur = cv2.GaussianBlur(clean, (0, 0), 2.5)
    soft = cv2.GaussianBlur(cv2.dilate(dm, np.ones((7, 7), np.uint8)).astype(np.float32) / 255,
                            (0, 0), 2)[..., None]
    soft = np.clip(soft - cv2.GaussianBlur(cv2.erode(dm, np.ones((9, 9), np.uint8))
                                           .astype(np.float32) / 255, (0, 0), 2)[..., None], 0, 1)
    clean = np.clip(clean * (1 - soft) + blur * soft, 0, 255).astype(np.uint8)

    # 2. Red accents -> grey. Weighting red higher than Rec.601 keeps calipers, intake lips and
    #    the wing end-plates a mid grey: they separate from the black wheels/intakes.
    f = clean.astype(np.float32) / 255
    b, g, r = f[..., 0], f[..., 1], f[..., 2]
    lum = 0.40 * r + 0.50 * g + 0.10 * b

    # 3. Upscale to working scale, then remove the painted-canvas texture (edge preserving).
    lum = cv2.resize(lum, (w * S, h * S), interpolation=cv2.INTER_LANCZOS4)
    lum = np.clip(lum, 0, 1)
    lum = guided(lum, lum, 3, 0.0025)
    # Paint flecks and scribbles from the source are far below nozzle size: drop small
    # bright/dark islands (area filter on the grey levels), then smooth the stair-stepped edges.
    q = (lum * 255).astype(np.uint8)
    q = area_opening(q, AREA_PX)
    q = area_closing(q, AREA_PX)
    lum = q.astype(np.float32) / 255
    lum = guided(lum, lum, 4, 0.0015)
    alpha = car_mask(h * S, w * S, S)
    return lum.astype(np.float32), alpha, f, dm


if __name__ == "__main__":
    import sys
    lum, a, f, dm = build_car(sys.argv[1])
    cv2.imwrite(sys.argv[2], (np.clip(lum * a + 0.15 * (1 - a), 0, 1) * 255).astype(np.uint8))
    print(lum.shape, float(lum[a > 0.5].mean()))
