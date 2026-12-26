"""
H3C rear-panel reference map.

World frame, used everywhere in this project:
    x = right, y = up, seen from BEHIND the printer; z = out of the panel, toward the viewer.
    Origin = centre of the purge outlet, on the outer face of the rear panel. Millimetres.

Nothing here is guessed. Every value carries where it came from:
    PUB    published by Bambu Lab
    3RD    published by a third party who designed a fitted part for the H3C
    PHOTO  solved from owner photographs of a real H3C (see docs/MEASUREMENTS.md), +/- as listed
    MEAS   cannot be known from outside: must be measured on the machine before final CAD
"""

# name: (value, plus_minus, source)
SRC = {
    "body_w":        (493.0, 0.0, "PUB"),
    "body_d":        (571.0, 0.0, "PUB"),
    "body_h":        (587.0, 0.0, "PUB"),
    "rear_clearance": (100.0, 0.0, "PUB"),
    "outlet_w":      (48.0, None, "3RD"),
    "outlet_h":      (118.0, None, "3RD"),
    "outlet_r":      (8.0, 1.5, "PHOTO"),
    # the chute liner shows as a rim just inside the cut-out, so the clear opening is smaller
    "outlet_rim":    (1.5, 0.7, "PHOTO"),
    # hook slots stamped in the panel under the outlet
    "hook_y":        (-72.8, 1.6, "PHOTO"),
    "hook_x_in":     (25.5, 1.2, "PHOTO"),
    "hook_x_out":    (36.6, 1.2, "PHOTO"),
    "hook_recess_h": (9.0, 1.5, "PHOTO"),
    "hook_recess_d": (3.6, None, "MEAS"),
    "sheet_t":       (1.2, None, "MEAS"),
    # keep-out features
    "gl_l": (-71.6, 1.2, "PHOTO"), "gl_r": (25.6, 1.6, "PHOTO"),
    "gl_t": (-130.4, 2.4, "PHOTO"), "gl_b": (-192.8, 3.5, "PHOTO"),
    "gr_l": (127.4, 2.4, "PHOTO"), "gr_r": (211.5, 4.4, "PHOTO"),
    "gr_t": (-136.7, 2.8, "PHOTO"), "gr_b": (-167.7, 3.1, "PHOTO"),
    "hat_l": (131.0, 2.1, "PHOTO"), "hat_r": (193.8, 3.4, "PHOTO"),
    "hat_t": (50.6, 1.9, "PHOTO"), "hat_b": (-52.4, 1.9, "PHOTO"),
    "sw_l": (-87.5, 1.6, "PHOTO"), "sw_r": (-57.9, 1.4, "PHOTO"),
    "sw_t": (-214.0, 3.9, "PHOTO"), "sw_b": (-266.6, 5.0, "PHOTO"),
    "lab_l": (-46.0, 1.6, "PHOTO"), "lab_r": (26.7, 1.8, "PHOTO"),
    "lab_t": (-214.6, 4.0, "PHOTO"), "lab_b": (-266.4, 5.0, "PHOTO"),
    "warn_l": (-18.4, 1.6, "PHOTO"), "warn_r": (24.7, 1.8, "PHOTO"),
    "warn_t": (-203.4, 3.8, "PHOTO"), "warn_b": (-211.4, 3.8, "PHOTO"),
    "pan_l": (-109.3, 1.6, "PHOTO"), "pan_r": (271.0, 3.0, "PHOTO"),
    "pan_b": (-301.6, 5.6, "PHOTO"), "pan_t": (285.4, 3.0, "PHOTO"),
}
V = {k: v[0] for k, v in SRC.items()}

# keep-out rectangles: (left, right, bottom, top)
KEEPOUT = {
    "left ventilation grille":  (V["gl_l"], V["gl_r"], V["gl_b"], V["gl_t"]),
    "right ventilation grille": (V["gr_l"], V["gr_r"], V["gr_b"], V["gr_t"]),
    "service panel":            (V["hat_l"], V["hat_r"], V["hat_b"], V["hat_t"]),
    "power switch and inlet":   (V["sw_l"], V["sw_r"], V["sw_b"], V["sw_t"]),
    "rating label":             (V["lab_l"], V["lab_r"], V["lab_b"], V["lab_t"]),
    "air-vent warning label":   (V["warn_l"], V["warn_r"], V["warn_b"], V["warn_t"]),
}

# screw heads (x, y), PHOTO
SCREWS = [
    (0.0, 66.7), (-0.6, -66.7), (53.7, 16.4), (107.7, 16.6),
    (51.9, -229.2), (104.7, -231.8), (196.6, -122.7), (195.0, -178.9),
    (-72.7, -205.0), (-102.8, -1.8), (-102.8, -134.0), (-102.8, -268.2), (-102.8, 131.6), (-102.8, 266.0),
    (264.0, 268.5), (264.0, 135.9), (264.0, 2.6), (264.0, -132.3), (264.0, -266.0), (172.5, 268.4),
    (-15.7, 268.4), (78.0, 268.4),
]
COLUMN_SCREWS = [(-114.6, 266.0), (-114.6, -1.8), (-114.6, -268.2), (276.4, 268.5), (276.4, 2.6), (276.4, -266.0)]
HATCH_SCREWS = [(140.3, 42.7), (185.9, 42.9)]
BRACKETS = [(-113.2, -60.5, 63.9, 87.1), (223.4, 276.5, 63.9, 87.1)]
OBLONGS = [(-79.2, 169.2, 153.3, 137.9), (242.1, 209.9, 195.4, 179.7)]
