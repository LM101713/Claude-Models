"""fits.py - THE ONE FILE for every tolerance, clearance and fit allowance.

Every printed part reads its fits from here (through config.py). When a test
coupon shows a fit is too tight or too loose, change ONE number here and
rebuild (python build_all.py). Never put a clearance number inside a part
file: tools/check_fits.py fails the build if one appears.

All values in millimetres. "Diametral" = on the diameter (both sides added
together). The test coupons (T1-T6, docs/TEST_CHECKLIST.md) tell you which
number to change and by how much.

NOTHING HERE HAS BEEN PROVEN ON A REAL PRINTER YET. The values are sensible
starting points for a 0.4 mm nozzle; the coupons exist to correct them.
"""

# ---------------------------------------------------------------------------
# A. GLOBAL HOLE UNDERSIZE COMPENSATION
# ---------------------------------------------------------------------------
# Added to the diameter of EVERY printed round hole. Printers make holes
# undersize; 0.10 is a typical start for a Bambu at 0.4 mm nozzle.
#   Coupon T1: all slip holes tight by the same amount -> raise this.
HOLE_COMP = 0.10

# Default gap between two printed parts that must slide together or just
# touch (tabs, lips, locating faces). Applied per side.
CLEARANCE = 0.20

# ---------------------------------------------------------------------------
# B. SLIP / CLEARANCE FITS (diameter offsets on top of nominal + HOLE_COMP)
# ---------------------------------------------------------------------------
#   Coupon T1 (hole ladder): one kind of slip hole wrong -> change its entry.
FIT = {
    "rail_3_slip":  +0.05,   # 3 mm guide rail sliding through a printed hole
    "shaft_8":      +0.05,   # 8 mm main shaft through printed parts (clearance)
    "insert_m3":     0.00,   # heat-set insert pilot hole (see INSERT_HOLE_DIA)
    "spigot":       +0.10,   # printed spigots / pegs / locating bosses into holes
}

# ---------------------------------------------------------------------------
# C. PRESS FITS = CRUSH RIBS (bearings, bushings, pins, magnets, trumpets...)
# ---------------------------------------------------------------------------
# The hole is CRUSH_RELIEF bigger than the part; small half-round ribs stand
# proud of the wall so their tips are `interference` smaller than the part.
# Pressing the part in flattens the ribs, so the fit is firm and centred over
# a +/-0.15 mm printer error without tuning. UNPROVEN: a 0.4 mm nozzle may
# not resolve the ribs, and PLA may crack instead of crushing.
#   Coupons T3 (bearings), T4 (bushings, wrist pins), T5 (D-pins, magnets):
#   part falls out -> raise that interference by 0.05; cracks the plastic or
#   needs a hammer -> lower it by 0.05.
CRUSH_RELIEF = 0.30            # bore oversize (diameter) behind the ribs
CRUSH_RIB_R = 0.6              # rib radius (a rib is ~2-3 extrusion lines wide)
CRUSH_LEAD = 0.8               # rib-free lead-in at each entry, so parts start square
LUG_BUSHING_LEAD = 2.0         # piston lug: rib-free entry, half the 4 mm bushing, so it stands straight by itself before pressing (D124)
CRUSH = {
    # name: (number of ribs, diametral interference at the rib tips)
    "bearing_608": (8, 0.30),   # 608 main bearing into end plate
    "bearing_686": (6, 0.30),   # 686 big-end bearing into con-rod
    "bushing_5":   (8, 0.02),   # 3x5x4 bronze bushing into rod small end / piston lug (T4e rod-ring ladder, 2026-11-19: 0.01 loose, 0.02 right, 0.03+ too tight; 0.05 needed a hammer in the real rods)
    "bushing_lug": (8, 0.00),   # the same bushing into the PISTON lug (D124: with the rods' 0.02 it needed a screw press on engine #1's PLA pistons, 2026-12-22; UNTESTED until the next piston print)
    "pin_3_lock":  (3, -0.12),  # the same wrist pin in pistons WITH the lock screws (D125): the screws hold it, so the hole may be a slip fit. -0.05 still had to be reamed on engine #1 (2026-12-22). UNTESTED until the next piston print
    "pin_3":       (3, -0.05),  # 3 mm wrist pin into piston bosses (T4f real-boss ladder at 0.16 layers, 2026-11-23: station 3 = -0.05 best; 0.10 from the flat T4d bar was too tight in the real pistons)
    "dpin_shaft":  (2, 0.15),   # damper on the front shaft: it only carries itself and must come off by hand for the belt (D129). It used dpin_6's 0.40, 1.5x a crankpin joint. UNTESTED until F8 is printed
    "dpin_6":      (2, 0.40),   # D-flat crankpin end: 2 ribs push the flat home (T5, 2026-11-14: 0.30 wobbled, 0.40 firm)
    "magnet_6":    (4, 0.25),   # 6x3 magnet pockets
    "magnet_6_thin": (4, 0.00), # the same magnet in the six thin posts (0.8 mm wall) of the front cover and the bellhousing: drop in + super glue, ribs would split the post (D129)
    "trumpet_14":  (6, 0.25),   # intake trumpet spigot into the head port
    "collector_14": (6, -0.10), # header pipe spigot into the COLLECTOR (D126: 4 pipes go in at once and the spigots are the weak spot, so slip fit; was trumpet_14). UNTESTED until plate F4
    "coil_10":     (4, 0.25),   # coil-pack shaft into its socket in the head top
    "rail_3":      (3, -0.12),  # guide-rail ends (valley beam + head): slip fit, the head caps the rail so nothing has to grip it (D126: was 0.05, tighter than the wrist-pin holes that had to be reamed at -0.05). UNTESTED until the next beam / head print
    "boot_9":      (3, 0.25),
    "ring_75":     (3, 0.15),   # RING_POCKET: steel M06P ring pressed into the bed face of a crank segment (UNTESTED, coupon T14 C)   # V8 spark-plug boot shaft into its head socket (printed in printed)
}
MAGNET_DEPTH_CLEAR = 0.3       # magnet pocket deeper than the magnet (pocket bottoms never hold it proud)

# ---------------------------------------------------------------------------
# D. SCREWS AND HEAT-SET INSERTS
# ---------------------------------------------------------------------------
#   Coupon T2 (insert ladder): insert loose / pushes out while melting ->
#   lower INSERT_HOLE_DIA by 0.1; plastic bulges / insert sits proud -> raise.
M3_CLEAR = 3.4          # through hole for an M3 screw shank (+ HOLE_COMP)
M3_CBORE = 6.2          # counterbore for the 5.5 mm head (+ HOLE_COMP)
PRINT_PIN_JOURNAL_SHRINK = 0.06   # STANDING printed pin only (D94, superseded by the lying pin below; kept for the V10 path)
# Printed crankpin P1, version 3 (D113): prints lying on a full-length flat. ONE diameter for the
# journals and the ends, chosen with gauge T13 (the largest finger a 686 slides onto by hand):
# a lying cylinder prints 0.05-0.15 over its drawn size on the flanks (layer steps), and the 686
# has to pass over the end, so journal and end can never be bigger than the bearing bore.
# The socket grip comes from the FLAT instead: it sits PRINT_PIN_FLAT from the axis, level with
# the socket's own flat (PIN_DIA / 2 - PIN_DFLAT + 0.05 + HOLE_COMP / 2), so the pin sits centred
# on the two crush ribs (machined pin: 0.10 lower, and a full 6.00 across).
PRINT_PIN_D = 5.95                 # drawn diameter of journals + ends; set from gauge T13 / T13b (2026-12-06, H2S: 5.95 slides, 6.00 tight; D122)
PRINT_PIN_LADDER = (5.75, 5.80, 5.85, 5.90, 5.95)   # gauge fingers / pin plates "1".."5"
PRINT_PIN_LADDER_BIG = (6.00, 6.05, 6.10, 6.15, 6.20)   # gauge T13b / pin plates "6".."10": the H2S prints the lying pin
                                                        # small, a 686 fell off even finger 5 (2026-12-06)
PRINT_PIN_FLAT = 2.60              # bed flat (= D-flat) below the pin axis
PRINT_PIN_TOP = 2.88               # top flat above the axis: total height 5.48 = a whole layer at 0.12 and 0.16, never over the bore
PRINT_PIN_EDGE = 0.15              # bed edges start this far inside the round and rise at 45 deg to meet it: the first
                                   # layers (squish, brim burrs, the >45 deg overhang that droops) stay inside the bearing bore
PRINT_PIN_LEAD = 0.30              # 45 deg lead-in on both end faces (bearing and socket start square)
PRINT_PIN_TAP_DEPTH = 13.0         # self-tap pilot from each end: takes M3 x 8 to M3 x 16 (3 mm solid left in the middle)
M3_SELFTAP_LYING = 2.70            # pilot printed as a HORIZONTAL hole (its roof sags; 2.65 was stiff and one screw seized)
RING_CARD_TAB = (0.7, 0.4)         # ring card: width, thickness of the break-off tab that holds each printed ring
# Ring lands (config RING_LAND, off by default; D118): on the faces of the crank pieces that
# print facing UP, the loose M06 ring is replaced by a raised land moulded onto the face.
RING_LAND_FLARE = 0.75             # the land widens by this much (per side) from its tip to the face: a 45 deg cone, no thin wall
RING_POCKET_DEPTH = 1.48           # RING_POCKET: the pressed-in ring M06P sits this deep in the bed face (ring = 0.75 + this = 2.23 thick).
                                   # 1.48 = 0.20 first layer + 8 x 0.16: on a layer line, so the printed pocket floor is where it is drawn
RING_POCKET_TOL = 0.03             # ... worst error assumed for that floor (it is a 0.4 mm wide overhang ring: almost no droop)
RING_LAND_STACK_TOL = 0.08         # worst print error assumed for one land's height (first layer + layer rounding), for the float check
M3_TAP = 2.5            # tap drill for the M3 threads in the MACHINED crankpin ends (drawing M01)
M3_D = 3.0              # nominal M3 thread diameter
M3_SELFTAP = 2.65       # pilot for an M3 screw cutting its own thread in a PRINTED part (D93: 2.5 printed too small and seized)
INSERT_HOLE_DIA = 4.05  # pilot hole for M3 x 5.7 heat-set inserts (4.6 OD type); T2 2026-11-23
INSERT_DEPTH = 6.5      # pilot hole depth (insert length 5.7 + melt room)
# Lead-in recess at the mouth of an insert hole: the insert (4.6 mm knurl) drops into it and
# stands upright by itself before the iron touches it, and the melted plastic has somewhere to
# go instead of bulging. NOT in the parts yet: coupon T2c picks the depth first (0 = no recess).
INSERT_LEAD_D = 4.8
INSERT_LEAD_DEPTH = 0.0
INSERT_LEAD_LADDER = ((4.8, 0.0), (4.8, 0.6), (4.8, 1.0), (4.8, 1.5), (5.0, 1.0))   # (recess diameter, depth) on coupon T2c
CAPTIVE_LIP_D = 2.75    # bottom-panel screw holes: 1 mm lip between thread major (3.0)
CAPTIVE_LIP_T = 1.0     #   and minor (2.46) so the M3 screw threads through once and
                        #   then stays captive in the panel. Coupon T1 row "CAP".

# ---------------------------------------------------------------------------
# E. MOVING-PART CLEARANCES (nothing printed touches anything moving)
# ---------------------------------------------------------------------------
PISTON_RADIAL_CLEARANCE = 0.8  # piston skirt to bore, per side: the piston never touches the bore
LUG_POCKET_CLEAR = 0.8         # piston guide lug to its slot in the bank, per side
PISTON_BOSS_GAP = 1.0          # rod small end side float (each side) between the piston bosses
AXIAL_FLOAT = 0.6              # crank end float at the rear (floating) bearing
PIN_SOCKET_CLEAR = 0.3         # crankpin socket deeper than the pin end (shoulder seats on the web)
RAIL_POCKET_EXTRA = 0.5        # head rail pocket deeper than the rail engagement
COIL_SHAFT_SHORT = 0.5         # coil-pack shaft shorter than its socket (body seats on the head)
COIL_COVER_HOLE_CLEAR = 1.0    # cam-cover hole around the coil-pack body, per side
TRUMPET_FRAME_HOLE_CLEAR = 1.0 # throttle-frame hole around the trumpet spigot, per side
MOTOR_BOSS_SLOT_CLEAR = 0.5    # bulkhead slot around the NEMA17 pilot boss, per side
PANEL_EDGE_CLEAR = 0.4         # bottom panel edge to its rabbet, per side
LOCATOR_DEPTH_CLEAR = 0.5      # bank locator hole deeper than the crankcase locator boss
PLATE_CLEAR = 0.3              # edition plate to its recess, per side
LID_TONGUE_CLEAR = 0.35        # V8 intake base tongue inside the lid mouth, per side (the mouth prints on the bed: room for its squished first layer, D128)
RUNNER_POCKET_CLEAR = 0.5      # V8 intake runner end inside its head pocket, per side
MOTOR_TENSION_TRAVEL = 3.0     # motor slot travel beyond each belt's nominal position (belt tension)

# ---------------------------------------------------------------------------
# F. MACHINED STEEL PARTS (drawings M01-M06) - shop tolerances, not print fits
# ---------------------------------------------------------------------------
RING_ID_CLEAR = 0.03           # M06 spacer ring bore over the 6.00 crankpin journal
# Gear backlash: NOT APPLICABLE - the engine has no gears (3:1 GT2 belt drive).
