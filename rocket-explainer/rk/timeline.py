"""The film's script: every shot, label, caption and panel, in seconds.

Pure data (no bpy), read by both the Blender side (story.py) and the compositor
(overlay.py), so the 3D and the type always agree on timing.

Figures are for this reference design and are approximate. They are worked out from
its tank volumes (LOX 1141 kg/m3, RP-1 820 kg/m3), a 282 s / 311 s first-stage
Isp, a 345 s upper-stage Isp, and seven 845 kN engines.
"""
FPS = 24
DURATION = 280.0


def F(t):
    """Seconds to a 1-based frame number."""
    return int(round(t * FPS)) + 1


# ------------------------------------------------------------------ chapters
CHAPTERS = [
    # (start, end, number, title)
    (8.0, 34.0, '01', 'The vehicle'),
    (34.0, 60.0, '02', 'Why stages'),
    (60.0, 114.0, '03', 'Inside the tanks'),
    (114.0, 170.0, '04', 'The engine'),
    (170.0, 238.0, '05', 'How it is built'),
    (238.0, 270.0, '06', 'Flight'),
]

# ------------------------------------------------------------------ shots (3D side)
SHOTS = [
    # name, start, end
    ('skin', 0.0, 8.0),
    ('elev1', 8.0, 34.0),
    ('elev2', 34.0, 60.0),
    ('cutreveal', 60.0, 66.5),
    ('descent', 66.5, 114.0),
    ('eng_turn', 114.0, 125.0),
    ('eng_flow', 125.0, 145.0),
    ('eng_cut', 145.0, 159.0),
    ('eng_gimbal', 159.0, 170.0),
    ('build', 170.0, 238.0),
    ('liftoff', 238.0, 247.0),
    ('staging', 247.0, 261.0),
    ('orbit', 261.0, 270.0),
    ('end', 270.0, 280.0),
]

# fades to the background colour (centre time, half-width in seconds)
FADES = [(8.0, 0.35), (60.0, 0.45), (66.5, 0.3), (114.0, 0.45),
         (125.0, 0.25), (145.0, 0.25), (159.0, 0.25), (170.0, 0.45), (238.0, 0.45), (247.0, 0.3),
         (261.0, 0.3), (270.0, 0.6)]

# descent stops: (target z, hold seconds); moves between take MOVE_S each
DESCENT_T0 = 66.5
DESCENT_LEAD = 0.8
DESCENT_START_Z = 50.5
DESCENT_STOPS = [(46.0, 3.6), (39.6, 4.3), (34.2, 4.3), (28.6, 4.3), (13.9, 4.3), (8.4, 4.3), (2.0, 5.2)]
DESCENT_MOVE = 2.2


def descent_schedule(t0=DESCENT_T0):
    """[(stop index, hold start, hold end)] for the descent shot."""
    out, t = [], t0 + DESCENT_LEAD
    for i, (z, hold) in enumerate(DESCENT_STOPS):
        t += DESCENT_MOVE
        out.append((i, t, t + hold))
        t += hold
    return out


# ------------------------------------------------------------------ labels
# mode 'up'/'down': text above/below the anchor at screen y = y (px), x offset dx.
# mode 'col': text block at a fixed screen position (x, y); side L/R sets the leader end.
LABELS = []


def L(t0, t1, anchor, title, sub='', mode='up', y=None, dx=0, x=None, side='L', idx=None):
    LABELS.append(dict(t0=t0, t1=t1, anchor=anchor, title=title, sub=sub, mode=mode, y=y, dx=dx, x=x,
                       side=side, idx=idx))


# chapter 1: the elevation, nose to the right
L(10.6, 21.0, 'ax_eng', 'Engine section', '7 engines · 845 kN each', 'down', y=800, dx=40, idx='A')
L(11.4, 21.0, 'ax_s1', 'Stage 1', 'Fuel tank, intertank, oxygen tank', 'up', y=270, dx=-40, idx='B')
L(12.2, 21.0, 'ax_is', 'Interstage', 'Hides the stage 2 engine', 'down', y=800, dx=-30, idx='C')
L(13.0, 21.0, 'ax_s2', 'Stage 2', 'One vacuum engine', 'up', y=270, dx=30, idx='D')
L(13.8, 21.0, 'ax_fair', 'Payload fairing', 'Satellite inside', 'down', y=800, dx=60, idx='E')

# chapter 2: the two stages after they part
L(49.2, 58.6, 'ax_s1', 'Stage 1', '280 t propellant · Δv ≈ 3.6 km/s', 'down', y=690, dx=0)
L(49.8, 58.6, 'ax_s2', 'Stage 2', '75 t propellant · Δv ≈ 6.0 km/s', 'down', y=690, dx=0)

# chapter 3: the descent; right column anchors sit on the y = 0 cut face, left on x = 0
_sched = descent_schedule()
_DESC = [
    [('fairing', 'Payload fairing', 'Two composite halves, split apart by\nseparation bolts once above the atmosphere', 'R'),
     ('payload', 'Satellite', 'Up to ≈ 9 t to low Earth orbit', 'L'),
     ('paf', 'Payload adapter', 'A clamp band holds the satellite\nuntil release', 'L')],
    [('s2_lox', 'Stage 2 · liquid oxygen', '−183 °C, in the forward tank', 'R'),
     ('common_bulkhead', 'Common bulkhead', 'One insulated dome divides the two\npropellants: shorter and lighter', 'R'),
     ('s2_rp1', 'Stage 2 · RP-1 kerosene', 'A refined jet-fuel kerosene', 'L')],
    [('s2_engine', 'Stage 2 engine', 'Same core as stage 1, on a gimbal', 'L'),
     ('nozzle_ext', 'Nozzle extension', 'Large and thin; radiation-cooled.\nOnly efficient in near-vacuum', 'L'),
     ('interstage', 'Interstage', 'Carbon-fibre shell carrying stage 2', 'R'),
     ('pusher', 'Separation pushers', 'Pneumatic pistons push the stages apart', 'L')],
    [('lox_dome', 'Forward dome', 'Helium enters here to keep the\ntank pressurised as it drains', 'R'),
     ('baffle', 'Slosh baffles', 'Rings that damp sloshing liquid', 'R'),
     ('s1_lox', 'Stage 1 · liquid oxygen', '≈ 195 t. Kerosene burns with ≈ 2.3×\nits own mass of oxygen', 'L'),
     ('he_line', 'Pressurisation line', 'Helium from the bottles below', 'L')],
    [('copv', 'Helium bottles', 'Carbon-overwrapped vessels at ≈ 300 bar', 'L'),
     ('avionics', 'Avionics', 'Flight computers, navigation, telemetry', 'L'),
     ('intertank', 'Intertank', 'Stringer-stiffened ring joining the tanks', 'R')],
    [('s1_rp1', 'Stage 1 · RP-1 kerosene', '≈ 84 t', 'R'),
     ('tunnel', 'LOX tunnel', 'A tube straight through the fuel tank', 'R'),
     ('downcomer', 'LOX downcomer', 'Feeds oxygen down to the engines', 'L')],
    [('thrust_structure', 'Thrust structure', 'Spreads 5.9 MN of thrust into the tank walls', 'R'),
     ('feed_lines', 'Feed manifolds', 'Rings share LOX (blue) and RP-1 (amber)\nbetween the seven engines', 'R'),
     ('engines', 'Engines ×7', 'Six around a centre engine; all of them\nswivel to steer', 'L'),
     ('heatshield', 'Heat shield', 'Keeps exhaust heat out of the engine bay', 'L')],
]
for (i, h0, h1), group in zip(_sched, _DESC):
    nl, nr = 0, 0
    for k, (a, title, sub, side) in enumerate(group):
        if side == 'R':
            pos = (1395, 250 + nr * 190)
            nr += 1
        else:
            pos = (120, 250 + nl * 190)
            nl += 1
        L(h0 - 0.9 + k * 0.35, h1 + 0.4, a, title, sub, 'col', x=pos[0], y=pos[1], side=side)

# chapter 4: the engine (anchors on the hero engine)
_E = [
    (115.6, 124.4, 'eng_turbopump', 'Turbopump', 'Turbine and two pumps on one shaft', 1395, 230, 'R'),
    (117.0, 124.4, 'eng_gas_generator', 'Gas generator', 'Small burner that drives the turbine', 120, 230, 'L'),
    (117.5, 124.4, 'eng_injector', 'Injector', 'Sprays and mixes the propellants', 120, 420, 'L'),
    (118.0, 124.4, 'eng_chamber', 'Combustion chamber', '≈ 3,300 °C · ≈ 97 bar', 120, 600, 'L'),
    (118.0, 124.4, 'eng_nozzle', 'Bell nozzle', 'Expands the gas to ≈ 3 km/s', 1395, 620, 'R'),
    (118.6, 124.4, 'eng_tvc', 'Gimbal actuators', 'Swivel the engine to steer', 1395, 430, 'R'),
    (119.2, 124.4, 'eng_exhaust', 'Turbine exhaust', 'Dumped overboard', 1395, 800, 'R'),
    # cutaway
    (148.6, 158.6, 'eng_injector_face', 'Injector face', 'Hundreds of coaxial elements', 1395, 250, 'R'),
    (149.2, 158.6, 'eng_chamber_cut', 'Combustion chamber', 'Copper-alloy liner', 120, 300, 'L'),
    (149.8, 158.6, 'eng_channels', 'Cooling channels', 'Fuel flows through the wall', 1395, 470, 'R'),
    (150.4, 158.6, 'eng_throat', 'Throat', 'Narrowest point: gas reaches the speed of sound', 120, 520, 'L'),
    (151.0, 158.6, 'eng_tubes', 'Tube-wall nozzle', 'Brazed tubes, also fuel-cooled', 1395, 700, 'R'),
]
for t0, t1, a, title, sub, x, y, side in _E:
    L(t0, t1, a, title, sub, 'col', x=x, y=y, side=side)

# ------------------------------------------------------------------ captions
# (t0, t1, text). The chapter tag is added automatically.
CAPTIONS = [
    (16.0, 33.4, 'A rocket is mostly tank. Two stages are stacked; each is a pair of propellant tanks '
                 'with engines at the bottom. About 90% of the lift-off mass is propellant.'),
    (35.2, 46.6, 'Every rocket obeys the same equation. The speed it can gain depends on how fast '
                 'its exhaust leaves, and on how much heavier it is full than empty.'),
    (47.0, 59.4, 'Orbit takes about 9.4 km/s. No single tank can be built light enough for that, so '
                 'halfway up the empty first stage is thrown away.'),
    (60.8, 66.2, 'Cut a quarter away and the inside is simple: four tanks, a lot of plumbing and '
                 'eight engines.'),
    (126.0, 135.4, 'The turbopump does the hard work. One turbine spins both pumps, which push about '
                   '270 kg of propellant a second into the chamber.'),
    (135.6, 144.6, 'Gas-generator cycle: a small burner takes about 3% of the propellant, burns it '
                   'fuel-rich to keep the turbine blades cool, and dumps the exhaust overboard.'),
    (147.0, 158.6, 'Regenerative cooling: before it is burned, the kerosene runs through channels in '
                   'the chamber wall, carrying away heat that would melt it.'),
    (160.2, 169.4, 'Steering: two actuators swing the engine a few degrees on its gimbal. Pointing '
                   'the thrust off the centre line turns the rocket.'),
    (231.0, 237.4, 'Before flight each stage is test-fired on a stand. The stages are then joined, '
                   'the encapsulated payload is attached, and the rocket rolls out to the pad.'),
]

# build steps: (start, title, text); the parts that fly in are listed in story.BUILD
BUILD_STEPS = [
    (170.8, 'Tank barrels', 'Aluminium-lithium plate is machined with a stiffening grid, rolled into '
                            'rings and joined by friction-stir welding: the metal is stirred, not melted.'),
    (177.0, 'Domes', 'Each tank is closed by two domes welded from formed panels. Finished tanks are '
                     'pressure-tested above flight pressure.'),
    (181.6, 'Oxygen tank', 'The oxygen tank is built the same way: six barrel sections and two domes.'),
    (187.4, 'Internals', 'Slosh baffles, the LOX downcomer and its tunnel, and the helium '
                         'pressurisation line go in before the tanks are joined.'),
    (192.6, 'Intertank', 'A stiffened ring joins the two tanks and carries the helium bottles and the '
                         'flight computers.'),
    (197.6, 'Thrust structure', 'Beams that spread the thrust of seven engines into the tank walls, '
                                'plus the feed manifolds and the heat shield.'),
    (203.0, 'Engines', 'Each engine is hung on its gimbal mount and connected to the feed lines.'),
    (209.0, 'Interstage', 'Forward skirt, cable raceway and the composite interstage finish stage 1.'),
    (214.0, 'Stage 2', 'Built in parallel: one tank with a common bulkhead, and a vacuum engine with a '
                       'large nozzle extension.'),
    (219.6, 'Payload', 'The satellite is bolted to its adapter and sealed inside the fairing in a '
                       'clean room.'),
]

# flight events: (film time, mission clock text, title)
FLIGHT_EVENTS = [
    (239.0, 'T+0:00', 'Lift-off'),
    (243.5, 'T+1:12', 'Max Q'),
    (248.6, 'T+2:41', 'Main engine cut-off'),
    (249.4, 'T+2:44', 'Stage separation'),
    (252.2, 'T+2:52', 'Stage 2 ignition'),
    (255.2, 'T+3:35', 'Fairing separation'),
    (262.4, 'T+8:47', 'Engine cut-off · orbit'),
    (265.2, 'T+9:40', 'Payload separation'),
]
FLIGHT_CAPTIONS = [
    (239.4, 246.6, 'Seven engines, 5.9 MN. The rocket clears the tower in about seven seconds and '
                   'pitches over towards its orbit.'),
    (248.0, 260.4, 'After 2 min 41 s the first stage is nearly empty. It is released, the second '
                   'stage lights, and once above the atmosphere the fairing is dropped.'),
    (261.4, 269.4, 'Nine minutes after lift-off the upper stage reaches orbit at about 7.8 km/s and '
                   'releases its satellite.'),
]

PANELS = [
    dict(kind='title', t0=0.6, t1=7.4),
    dict(kind='specs', t0=21.4, t1=33.0),
    dict(kind='dims', t0=15.0, t1=31.6),
    dict(kind='equation', t0=36.0, t1=58.8),
    dict(kind='massbar', t0=39.0, t1=47.0),
    dict(kind='flow_legend', t0=125.6, t1=158.6),
    dict(kind='flight', t0=238.6, t1=269.6),
    dict(kind='summary', t0=270.6, t1=280.0),
    dict(kind='scalebar', t0=9.0, t1=59.0),
]
