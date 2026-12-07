# Autonomous Exploration Rover: Architecture Proposal (Milestone 0)

**Date:** 2026-12-07 · **Status:** proposal for review. Nothing purchased, no CAD yet.

This document sets the overall engineering direction. It compares the main mechanical and
electronic options, recommends one, and ranks the biggest risks. Every number is labelled:

- **VERIFIED**: read from a manufacturer page, datasheet or vendor source code, with the source listed in §11.
  Prices marked VERIFIED are *reported* prices seen on 2026-12-07 or earlier. Memory-driven price changes
  were frequent in 2026, so every price gets checked again in the BOM milestone before you buy.
- **ESTIMATE**: an engineering estimate or a price range that has **not** been checked yet.
- **CALC**: produced by [`../analysis/sizing.py`](../analysis/sizing.py) from the inputs listed there.

---

## 1. Recommendation at a glance

| Area | Recommendation | Main alternative kept open |
|---|---|---|
| Mobility | **6-wheel rocker-bogie, all six wheels driven, skid steer.** Hidden internal differential. Aluminium load path, printed fairings. | 4-wheel side-rocker (articulated 4WD) if the budget must stay under about $900 |
| Wheels | ~120 mm rubber crawler-class tyres, bearing-supported hubs | Direct drive on the gearbox shaft (decided in Milestone 3) |
| Drive motors | Brushed 12 V metal gearmotors with quadrature encoders. Reference part: Pololu 37D 70:1, 64 CPR | goBILDA-class planetary gearmotors (compare in BOM) |
| Main computer | **Raspberry Pi 5, 8 GB**, Ubuntu 24.04, ROS 2 **Jazzy** | Jetson Orin Nano Super or N150 mini-PC later. The compute bay is sized to allow the swap. |
| Real-time controller | **ESP32-S3** for motors, encoders and safety reflexes. **USB serial link with a framed binary protocol** into a `ros2_control` hardware interface. | Teensy 4.1. micro-ROS is not used for v1. |
| Perception v1 | 2D DTOF LiDAR (Slamtec RPLIDAR C1 class), 9-axis IMU, 4 downward ToF cliff sensors, front and rear bumper switches, wheel encoders | Camera in stage B. Depth camera and GNSS in stage C. |
| Power | **LiFePO4 4S (12.8 V) about 6 Ah** with BMS. Separate motor and logic branches. Hardware e-stop cuts the motor branch only. | 3S/4S Li-ion (lighter, but less safe to charge indoors) |
| Navigation stack | `ros2_control` diff-drive (3 wheels per side) → `robot_localization` EKF → `slam_toolbox` → Nav2 + collision monitor → frontier explorer → mission manager | Lyrical Luth migration later |
| Safety | 4 independent layers: hardware → MCU reflexes → Nav2 → mission. Any one layer can stop the rover without the layers above it. | none: this part is fixed |
| Build order | Stage A: rolling chassis and safety · Stage B: indoor autonomy · Stage C: outdoor sensing · Stage D: arm and advanced AI | |

---

## 2. What the brief actually demands

These are the requirements that drive the architecture, derived from the brief:

1. **Real autonomy indoors and outdoors.** Outdoors is several times harder than indoors (see risk R1). The
   architecture must reach *reliable indoor autonomy first* and grow into outdoors without a redesign.
2. **Reliability over features.** The parts that cause most real-world failures (drivetrain, power, connectors,
   safety stops) get the money and the design time. Advanced sensing is staged.
3. **A reusable platform.** This needs fixed mechanical, electrical and software interfaces from day one. They
   are cheap to define now and expensive to add later.
4. **A professional field-rover look.** The suspension must be part of the design language, not hidden or
   apologised for. That favours articulated suspensions with sculpted covers.
5. **Budget:** a first purchase of about $700–900, staged growth, and $4,000 as an absolute ceiling.

### Draft performance targets (to be confirmed or changed in Milestone 1)

| Target | Value | Basis |
|---|---|---|
| Mass, v1 with battery | ≤ 9 kg (sizing uses 8 kg) | ESTIMATE |
| Reserved payload | 2–3 kg (future arm, sensors) | ESTIMATE |
| Envelope | ≈ 500 L × 400 W × 300 H mm (excluding mast). Fits through any 700 mm door. | ESTIMATE |
| Autonomous cruise speed | 0.3 m/s indoors, 0.5 m/s outdoors | chosen so cliff stopping works (§6) |
| Top speed | ~0.8–0.9 m/s (free speed 1.0 m/s) | CALC |
| Step climb | ≥ 80 mm, stretch 100 mm | ESTIMATE. Rocker-bogie rule of thumb is up to about one wheel diameter; to be tested |
| Grade | 20° sustained on grass, 30° short | CALC: 14–16 % of motor stall torque |
| Ground clearance | 90–100 mm | ESTIMATE |
| Runtime | ≥ 60 min of mixed outdoor use with 20 % reserve | CALC gives ~85 min outdoor and ~165 min indoor, from *assumed* power draw |
| Static tip-over | ≥ 45° in every direction | CALC: ~49–50° |
| Safety reaction | MCU stops the motors ≤ 60 ms after a cliff, bump or tilt event | design target |
| Indoor map | single-storey home (~200 m²), 5 cm grid | typical for `slam_toolbox` |
| Weather | splash-resistant, dry-weather use only in v1 | scope decision |

---

## 3. Mechanical architecture

### 3.1 Options compared

Scores run from 1 (poor) to 5 (excellent) and reflect my engineering judgement, not measurements.

| Option | Terrain (steps, rough ground) | Indoor manoeuvring | Cost and parts count | Reliability / simplicity | Odometry quality | Look (field rover) | Arm platform stability | **Total** |
|---|---|---|---|---|---|---|---|---|
| **A. 6WD rocker-bogie, skid steer** | 5 | 3 | 3 | 3 | 3 | 5 | 5 | **27** |
| B. 6WD rocker-bogie + 4-corner steering (JPL-style) | 5 | 4 | 1 | 2 | 4 | 5 | 5 | 26 |
| C. 4WD side-rocker (articulated), skid steer | 3 | 3 | 4 | 4 | 3 | 4 | 4 | 25 |
| D. 4WD rigid skid steer | 2 | 3 | 5 | 5 | 3 | 2 | 3 | 23 |
| E. 6WD independent sprung trailing arms | 4 | 3 | 2 | 3 | 3 | 3 | 3 | 21 |
| F. Tracks | 4 | 2 | 3 | 2 | 1 | 3 | 4 | 19 |

The reasons behind the scores:

- **Rocker-bogie (A, B)** keeps all six wheels loaded on uneven ground with no springs. It can climb obstacles
  close to a wheel diameter at low speed, and it carries a future arm on six contact points. It is also the
  architecture that most looks like a field-research rover. A useful side effect for autonomy: the
  differential makes the body pitch the *average* of the two rockers, so the LiDAR scan plane swings about
  half as much as it would on a rigid chassis.
  Its weaknesses: it is undamped, so it is meant for slow speeds (fine for autonomy at 0.3–0.5 m/s). It
  has more pivots to build well. With skid steering, the front and rear wheels scrub sideways in turns.
- **Corner steering (B)** removes the scrubbing and improves odometry. But it adds 4 steering actuators with
  position feedback (10 actuators in total) and complex corner modules. It also roughly doubles the work in the
  part of the build most likely to fail. That is the wrong trade for v1.
- **4WD side-rocker (C)** is option A without the bogies. Each side is one beam with two wheels, and the two
  beams are linked by the same differential. It costs two fewer motors and climbs worse: the usual estimate
  is about half a wheel diameter. Its skid-steer turning load is about twice option A's (see §3.3).
- **Rigid 4WD (D)** is the cheapest and most reliable, but it lifts wheels on uneven ground and looks like a
  toy robot. Rejected.
- **Tracks (F)** slip by design, so wheel odometry is nearly useless. They also draw a lot of power when
  turning, can throw a track, and mark floors. Rejected for a SLAM-driven indoor/outdoor rover.

### 3.2 Recommendation: option A, 6WD rocker-bogie, skid steer

**Why:** it gives the best terrain capability and the right look for a moderate extra cost. The sizing in
§3.3 shows the skid-steer drawback is manageable with ordinary motors. This drawback was my main concern.

**Drawbacks you are accepting:**
- About $170–230 more than option C (2 more motors, 1 more motor driver, more pivots and bearings). ESTIMATE.
- 6 encoders to read. This rules out the classic ESP32 because of pin count (§4.3).
- Skid turns scuff carpet, and wheel odometry is poor during turns. Fusing the IMU yaw covers the odometry,
  and motor torque margin covers the extra turning load. Corner steering stays available as a later
  redesign of the corner modules only.
- More pivots to make well. Every pivot gets a steel shaft and a pair of ball bearings, never plastic on plastic.

### 3.3 First-pass sizing (CALC; quasi-static models with stated assumptions)

Reference motor (VERIFIED specs): Pololu 37D 70:1 12 V with 64 CPR encoder. At 12 V: 150 rpm free speed,
27 kg·cm (2.65 N·m) and 5.5 A at stall. Rover at 8 kg with 120 mm wheels, wheelbase 0.34 m, track 0.36 m:

| Case | Torque per wheel, 6WD | % of stall, 6WD | % of stall, 4WD |
|---|---|---|---|
| Level, short grass | 0.12 N·m | 4 % | 6 % |
| 20° grade, grass | 0.38 N·m | 14 % | 20 % |
| 30° grade, hard surface (burst) | 0.41 N·m | 16 % | 21 % |
| Turn in place, carpet | 0.32 N·m | 12 % | 23 % |
| Turn in place, concrete | 0.42 N·m | 16 % | **30 % (limit)** |

Rule of thumb: keep continuous load at or below 30 % of stall for motor life. With six motors, every case is
well inside that limit. The middle wheels sit near the yaw centre, so they add thrust without adding scrub.
That is why the 6WD turns more easily than the 4WD. The spare torque is for step climbing, which this
static model does not cover and which must be tested on the bench.

Other results: free speed is about 1.0 m/s at 12.8 V. With all six motors stalled the draw is **~35 A**, which
sets the fuse, BMS and wiring sizes. Static tip-over is about 50° sideways and 49° fore and aft.
Wheelbase/track is 0.94; skid steering wants this ≤ 1.0. Encoder resolution is 4,480 counts per wheel
turn (0.084 mm per count), with up to **11.4 k edges/s per motor**.

### 3.4 How it should look and be built

- **Load path in metal.** The chassis is an aluminium frame (2020 extrusion or bent/cut plate; decided in
  Milestone 3). Rockers and bogies are aluminium tube or plate. Pivots are 8–10 mm steel shafts in flanged
  ball-bearing pairs. Wheel hubs run on their own bearings so the gearbox does not carry wheel impacts.
- **Printed parts where print is right:** sculpted body shell, rocker and bogie fairings (the arms are covered,
  not exposed), sensor mounts, electronics tray, cable guides and bumpers. Use ASA or PETG outside (PLA softens
  in sun and hot cars). Use PETG-CF or PA-CF for brackets that carry modest loads.
- **Hidden differential.** Each rocker shaft enters the body. Inside, a short crank drives a pushrod (rod-end
  bearings) to a central pivoting beam under a removable top panel. This gives the Curiosity-style averaging
  without the exposed bar on the deck.
- **Proportions.** 120 mm wheels, 90–100 mm clearance, and the body slung low between the rockers so the
  centre of gravity stays near 150 mm. The rocker pivot sits just below the top of the body sides so the arm
  line reads as part of the body.
- **Printer fit.** Your Bambu H2C prints up to 325 × 320 × 325 mm (single left nozzle; VERIFIED). The ~500 mm
  body shell is therefore split into panels that each fit within about 300 mm and bolt to the metal frame.
  Panel seams become styling lines.
- **Finish:** graphite and dark-grey shell, forest-green/olive panels, safety yellow only on the e-stop, the
  tow/lift points and the bumper edges.

---

## 4. Computing and electronics architecture

### 4.1 Main computer options

| Option | Reported price (VERIFIED report) | Strengths | Weaknesses |
|---|---|---|---|
| **Raspberry Pi 5, 8 GB** | ~$175 list per Nov-2026 press reports; one retailer at $200 | 5–8 W (ESTIMATE). Small. Large ROS 2 community. Ubuntu 24.04 supports it. CSI camera ports. Optional AI accelerator HAT later. | CPU only: vision-heavy AI is limited. Price nearly doubled during 2026. |
| Raspberry Pi 5, 4 GB | ~$110–130 (reports vary) | Saves ~$60 | Little headroom for camera pipelines, rosbag recording and the exploration stack together |
| Jetson Orin Nano Super | $399 since July 2026 (launched at $249) | CUDA GPU for vision and AI | 2–3× the price, more power, JetPack ties the Ubuntu/ROS version |
| Intel N150 mini-PC, 16 GB | median ~$349 in one survey (date unclear) | Strong CPU, x86 packages, 16 GB | Bulky, 6–15 W, needs a 12 V→19 V or similar supply |

**Recommendation: Pi 5 8 GB.** 2D SLAM, Nav2, sensor fusion and exploration are CPU workloads that a Pi 5
handles at the speeds we plan to drive. All real-time work runs on the MCU, and every interface is a
standard ROS 2 topic or `ros2_control`, so **the computer is replaceable.** The electronics tray gets a
compute bay large enough for a Jetson Orin Nano devkit, plus a spare regulated supply rail. The
Pi 5 4 GB is an acceptable way to save money if needed. We would confirm memory use in simulation first.

### 4.2 ROS 2 distribution

**Jazzy Jalisco on Ubuntu 24.04** (LTS to May 2029). Nav2, `slam_toolbox`, `robot_localization`,
`ros2_control` and Gazebo Harmonic all have mature arm64 releases for it. **Lyrical Luth** (released
May 2026, LTS to May 2031, Ubuntu 26.04) is the long-term target. I could confirm that Nav2 has been released
for Lyrical, but **not** that its arm64 binaries are complete, so migration waits until that is checked.

### 4.3 Real-time microcontroller (verified finding that changes the brief's suggestion)

Six quadrature encoders at up to 11.4 k edges/s each should be counted in hardware, not in software. From
Espressif's own driver source (VERIFIED, `pcnt_ll.h`):

| MCU | Hardware pulse counters | Usable GPIO | Fit for 6 motors + 6 encoders + sensors |
|---|---|---|---|
| ESP32 (classic) | **8 units** | ~24, several of them boot-strapping or input-only pins | Encoders fit, but **not enough pins** for 6 motor channels, 12 encoder pins, I²C, bumpers and e-stop sense |
| **ESP32-S3** | **4 units** | ~36 on a DevKitC-1 (fewer on octal-PSRAM modules) | Pins fit. 4 encoders in hardware plus 2 by GPIO interrupt (~23 k interrupts/s; ESTIMATE <10 % of one core) |
| Teensy 4.1 | 4 hardware quadrature decoders, plus interrupt decoding on any pin | 55 | Fits comfortably. No wireless. |

**Recommendation: ESP32-S3**, as a family you already proposed, with enough pins. Its Wi-Fi/ESP-NOW can carry a
**wireless heartbeat e-stop**, and its dual core lets one core run the 200 Hz control loop. **Gate:** in
Milestone 9 we run all six motors at full speed on the bench and compare counts against a hand-measured
wheel rotation. If the two interrupt-decoded channels lose counts, we switch to Teensy 4.1. The firmware
abstraction makes that a board change, not a redesign. With option C (4WD), a classic ESP32 or an S3 would
handle all encoders in hardware.

### 4.4 Link between the MCU and the Pi: custom serial protocol, not micro-ROS

| | **USB serial + `ros2_control` hardware interface (recommended)** | micro-ROS on the ESP32 |
|---|---|---|
| Determinism | Fixed-size binary frames (COBS framing + CRC) at 100–200 Hz | DDS-XRCE agent between MCU and Pi adds another component that can fail |
| Testing | Protocol and interface can be unit-tested on a PC with no hardware. I can do this here. | Needs the agent running to test |
| MCU freedom | Any MCU (ESP32-S3 ↔ Teensy swap is painless) | Tied to micro-ROS ports and their distro support |
| Cost | We write ~500 lines of C++ for the protocol and interface | Less custom code |

The Pi side uses the standard `diff_drive_controller`. It accepts several wheels per side, so the 6WD skid
steer needs no custom kinematics.

### 4.5 Sensors for v1

| Sensor | Recommendation | Why | Notes |
|---|---|---|---|
| 2D LiDAR | Slamtec **RPLIDAR C1** (DTOF): $69–80 reported | Official ROS 2 driver, cheap, good enough for indoor SLAM | Upgrade path is LDROBOT STL-27L ($142–160 reported, 25 m range) for outdoors. A 3D LiDAR is stage D. |
| IMU | BNO085-class 9-axis with on-chip fusion | Gives orientation directly for the MCU tilt-stop and good yaw for the EKF | Use its SPI or UART mode; its I²C mode has known clock-stretching problems on some MCUs (ESTIMATE, to check) |
| Cliff | 4 × VL53-series ToF, angled forward-down at the 4 corners | Small, I²C, measure distance rather than reflectance | Dark carpet, glossy floors and sunlight all affect them (risk R3) |
| Contact | Floating front and rear bumpers on microswitches | Last-resort collision detection that does not depend on software | |
| Wheel odometry | 6 × motor encoders | | |
| Battery | INA228/INA226-class current and voltage monitor | Measures energy used. Needed for return-to-home. | |
| Camera (stage B) | Pi Camera Module 3 Wide or similar | Recording, remote viewing, first vision experiments | Not needed for 2D navigation |
| Stage C | Depth camera (OAK-D Lite or RealSense class), GNSS (u-blox M10 class; RTK later) | Below-scan obstacles, terrain, outdoor localisation | Prices not checked yet |

### 4.6 Motor drivers

Use three dual-channel brushed-DC drivers rated for **≥ 6 A continuous and above the 5.5 A stall current per
channel**, with PWM+DIR inputs, an enable or sleep pin the e-stop can pull, and ideally current sensing.
The exact part is chosen in the BOM milestone; candidates include Cytron and Pololu dual drivers.

---

## 5. Power system

```
LiFePO4 4S ~6 Ah ──BMS (≥ 20 A cont., to verify)──Main fuse──Key switch──┬── E-STOP contactor/relay ── Motor fuses ── 3 × dual motor drivers
   (12.8 V nom., 14.6 V full)                                             ├── 5.1 V / 5 A buck ── Pi 5 (+ USB: LiDAR, camera)
                                                                         ├── 5 V / 3.3 V buck ── ESP32-S3, IMU, ToF, bumpers
                                                                         ├── Accessory bus 12 V, fused (future arm, sensors)
                                                                         └── INA current/voltage monitor (main shunt)
Charge port on the body → off-board LiFePO4 charger (automatic docking is a later feature)
```

- **Why LiFePO4:** it is the safest common lithium chemistry for a plastic-bodied robot charged indoors,
  and it lasts more cycles. Its flat 12.8 V curve suits 12 V motors. Cost: about twice the weight of Li-ion
  for the same energy (roughly 0.8–1 kg for 77 Wh; ESTIMATE).
- **Energy:** 77 Wh nominal, ~65 Wh usable. CALC runtime is ~85 min outdoors and ~165 min indoors, but those
  power draws are assumptions, to be measured in Milestone 9.
- **The e-stop cuts only the motor branch.** The computer and MCU stay alive, so logs survive and the
  rover can report why it stopped. The MCU also puts the drivers into brake.
- **Compatibility checks for the BOM:** the BMS continuous rating against a ~35 A all-stall case, which
  firmware current-limits to about 20 A; 12 V motors at 14.6 V full charge; the Pi 5 needs 5 V/5 A for full
  USB power, otherwise it limits USB current.

---

## 6. Safety architecture

Each layer can stop the rover **without help from the layers above it**:

| Layer | Runs on | Triggers | Action |
|---|---|---|---|
| **L0 Hardware** | wiring | e-stop button (on the rover and wireless heartbeat), fuses, BMS cut-off | Motor power removed. No software involved. |
| **L1 MCU reflexes** | ESP32-S3, 200 Hz | cliff ToF, bumper, tilt above threshold (IMU), **command watchdog** (no valid command from the Pi for 200 ms), stalled wheel (current high, encoder still), encoder/command mismatch, under-voltage | Brake to zero within ≤ 60 ms. Latch the fault. The Pi must clear it explicitly. Motion that backs *away* from a cliff may be allowed. |
| **L2 Navigation** | Pi, Nav2 | LiDAR costmaps, Nav2 **collision monitor** (slow-down and stop zones), speed limits by zone | Slow down, stop, replan |
| **L3 Mission** | Pi | battery reserve, geofence, localisation confidence lost, stuck detection, health diagnostics | Return home, hold position, or end the mission |

**Cliff geometry (CALC):** with 60 ms latency and 1 m/s² braking, stopping takes 63 mm at 0.3 m/s and
155 mm at 0.5 m/s. The cliff sensors must therefore see **≥ 100 mm ahead of the front tyre at 0.3 m/s and
≥ 190 mm at 0.5 m/s**. This sets the indoor speed limit near stairs and the mounting angle of the sensors.
It is the main reason v1 cruises at 0.3 m/s indoors.

Wireless heartbeat e-stop: a handheld ESP32 with a latching button sends a packet every 50 ms. The rover
stops if the button is pressed **or** packets stop arriving. This is essential for outdoor testing, where
nobody can run after the rover to press its button.

---

## 7. Autonomous software architecture

```
                         ┌──────────── Mission manager (state machine / behaviour tree) ───────────┐
                         │  IDLE → EXPLORE → RETURN_HOME → DOCKED,  FAULT from any state             │
                         └──┬──────────────┬─────────────────┬──────────────────┬─────────────────┘
               Frontier explorer   Battery manager (Wh used,   Health monitor      Map store
               (picks goals)       Wh/m, return trigger)       (diagnostics)       (save/load)
                         │
                       Nav2: planner (Smac 2D) · controller (Regulated Pure Pursuit to start, MPPI if CPU allows)
                             costmaps (LiDAR, cliff/bumper events) · collision monitor · recoveries
                         │
     slam_toolbox (map + localisation) ◄── robot_localization EKF (wheel odom + IMU) ◄── LiDAR
                         │
     ros2_control: diff_drive_controller (3 wheels/side) ◄── custom hardware interface ◄── USB serial ── ESP32-S3
```

- **Simulation first.** The same URDF/xacro model runs in Gazebo Harmonic. I can build and test the
  navigation, exploration and return-home logic headless in this environment before any hardware exists.
  Simulation results will be reported as simulation results, never as hardware tests.
- **Return-home logic:** measure energy per metre while driving. Trigger a return when the remaining usable
  energy is less than 1.5 × (energy for the planned path home) plus a fixed reserve.
- **Exploration:** frontier-based. I will evaluate the community `m-explore-ros2` port, and write our own
  frontier node if it is not maintained well enough for Jazzy.
- **Visualisation and debugging:** Foxglove or RViz from a laptop. Rosbag recording is on by default during tests.

---

## 8. Platform interfaces (modularity)

| Interface | Definition (to be fixed in Milestone 3/4) |
|---|---|
| Electronics tray | Removable sled on rails. A 25 mm grid of M3 threaded inserts. All harnesses meet at one bulkhead of keyed connectors, so the tray comes out in under 2 minutes. |
| Top deck | Two T-slot rails (2020 profile, M5) along the deck, plus a sensor mast socket with a fixed LiDAR height and a camera head plate |
| Front payload interface | A bolt pattern on the **metal frame** (not the shell) for a future arm, with a reserved 2–3 kg mass budget |
| Accessory power | Fused 12 V port (~5 A) and 5 V port with keyed connectors. The arm gets its own fused 12 V branch, or a second battery if its servos need it. |
| Data | USB 3 and Gigabit Ethernet from the Pi for heavy sensors, I²C/UART breakout for small sensors. CAN bus is reserved in the harness for future modules. |
| Software | Each module brings a xacro macro, a launch file and a named mount frame in the URDF. Adding a sensor never edits the base robot. |

---

## 9. Staged budget (honest version)

Few prices are verified yet. This table is for *planning the stages*, not for buying.

| Stage | Contents | 6WD (recommended) | 4WD side-rocker |
|---|---|---|---|
| **A: rolling chassis and safety** | motors (6 × $60.95 VERIFIED snapshot = $366), drivers, ESP32-S3, IMU, cliff ToF, bumpers, LiFePO4 + charger, power distribution and e-stop, aluminium, bearings, shafts, fasteners, tyres, filament | **~$860–1,190** ESTIMATE | ~$690–990 ESTIMATE |
| **B: indoor autonomy** | Pi 5 8 GB (~$175–200 reported), cooling and storage, RPLIDAR C1 ($69–80 reported), optional camera | **~$275–400** | same |
| **v1 complete (A+B)** | | **~$1,140–1,590** | ~$965–1,390 |
| C: outdoor sensing | depth camera, GNSS, STL-27L LiDAR, weatherproofing | not yet estimated | |
| D: arm and advanced AI | arm, AI accelerator or Jetson | not yet estimated | |

**Plainly:** the first purchase, stage A, fits your $700–900 target with the 4WD and runs slightly above it
with the 6WD. A *complete* autonomous v1 is more likely **$1.1–1.6k**. That is still well under your $4k
ceiling, but above the initial target. The main reason is that memory shortages raised single-board
computer prices sharply in 2026. Ways to get closer to $900: Pi 5 4 GB (saves ~$60), the 4WD option
(saves ~$170–230), or reusing tools, wire and filament you already have. I do **not** recommend cheap
no-name gearmotors, because the drivetrain is the part you asked me to protect.

Not included: tools (crimpers for the connectors, a multimeter, a soldering station, a way to cut aluminium).
Tell me what you already have.

---

## 10. Biggest engineering risks (ranked)

| # | Risk | Why it matters | Mitigation |
|---|---|---|---|
| R1 | **Outdoor autonomy is far harder than indoor** | A 2D LiDAR sees tall grass as walls, hits the ground on slopes, and finds no features in open space. GNSS is only good to a few metres without RTK. Sunlight degrades IR sensors. | v1 outdoor scope is limited to paths, patios and short lawns inside a geofence. Stage C adds depth and GNSS. Success is measured per environment. |
| R2 | **Cliff and stair detection fails on some surfaces** | Black carpet, glossy floors, stair nosings and sunlight can fool ToF sensors. A fall is the most likely way to destroy the rover. | Redundant sensors, low indoor speed near unknown edges, a "no data counts as a cliff" rule, and a test matrix of floor types before any unsupervised run. A depth camera adds a second sensing method later. |
| R3 | **Skid-steer loads and odometry** | Scrubbing loads the pivots sideways, stresses motors on carpet, and makes yaw odometry poor. | Wheelbase/track ≤ 1 (0.94), torque margin (CALC 12–16 % of stall), IMU-fused yaw, metal pivots, early drivetrain test rig. |
| R4 | **Budget creep** | Compute prices are volatile. Connectors, fasteners, failed prints and tools add up. | Staged purchasing, a verified BOM with a 10 % contingency line, no stage-C purchases before stage B works. |
| R5 | **Obstacles below or invisible to the 2D scan** | Chair bases, cables, pet bowls, glass and mirrors | Bumpers, conservative footprint padding, a depth camera in stage C, keep-out zones in the map |
| R6 | **Printed parts creep or soften** | PLA deforms around 55 °C in sun or a hot car. Thin printed brackets creep under constant load. | Metal for every load path. ASA/PETG exterior. PETG-CF/PA-CF for brackets. Heat-set inserts, not plastic threads. |
| R7 | **Power-system faults** | ~35 A stall case, lithium chemistry, vibration-loosened connectors | LiFePO4, fusing per branch, locking connectors, strain relief, current limiting in firmware, e-stop on the motor branch |
| R8 | **Software integration and tuning time** | Nav2, TF and EKF tuning take time. Problems often appear only on hardware. | Simulation-first, subsystem bring-up in order, rosbag records of every test, one change at a time |
| R9 | **Heat and environment** | A Pi 5 enclosed in a sunlit shell throttles. Dust and water get in. | Ducted active cooling, a vented tray, and dry-weather scope for v1 |
| R10 | **Encoder counting on the ESP32-S3** | 2 of the 6 encoders are counted in software (§4.3) | Bench gate in Milestone 9. Teensy 4.1 is the fallback. |

---

## 11. Sources for VERIFIED items

- Pololu 37D 70:1 12 V 64 CPR gearmotor #4754 (specs, $60.95 single-unit price in the page snapshot): <https://www.pololu.com/product/4754> · motor-only #4750 (10,000 rpm, 64 CPR): <https://www.pololu.com/product/4750>
- ESP32 vs ESP32-S3 pulse-counter units (8 vs 4): ESP-IDF `components/esp_hal_pcnt/<target>/include/hal/pcnt_ll.h` (`PCNT_LL_UNITS_PER_INST`) and v5.2 `soc_caps.h`, <https://github.com/espressif/esp-idf>
- Raspberry Pi 5 price rises in 2026: <https://www.raspberrypi.com/news/more-memory-driven-price-rises/> · <https://www.techradar.com/pro/raspberry-pi-5-price-hike-means-the-16gb-model-now-costs-three-times-what-it-did-at-launch-and-of-course-the-global-ram-shortage-is-to-blame> · <https://phoronix.com/news/Raspberry-Pi-5-16GB-385> · Adafruit 8 GB listing: <https://www.adafruit.com/product/5813>
- Jetson Orin Nano Super price change to $399: <https://cnx-software.com/2026/07/22/nvidia-increases-the-price-of-jetson-modules-and-devkits-by-up-to-101>
- N150 mini-PC pricing: <https://computingforgeeks.com/mini-pc-prices/> · <https://www.tomshardware.com/raspberry-pi/raspberry-pi-and-mini-pc-home-lab-prices-hit-parity-as-dram-costs-skyrocket-price-hikes-force-hobbyists-to-weigh-up-performance-versus-power-consumption>
- RPLIDAR C1 and STL-27L prices: <https://www.dfrobot.com/search-rplidar.html> · <https://www.waveshare.com/product/modules/sensors/rplidar-c1.htm> · <https://www.github.com/kaiaai/awesome-2d-lidars>
- Bambu Lab H2C build volume: <https://tomshardware.com/3d-printing/bambu-lab-h2c-review> · <https://3dmart.com.tw/en/products/bambu-lab-h2c-3d-printer-full>
- ROS 2 Lyrical Luth release (May 2026, LTS to 2031): <https://docs.ros.org/en/lyrical/Releases/Release-Lyrical-Luth.html>

---

## 12. Decisions needed before Milestone 1

1. **Mobility:** 6WD rocker-bogie (recommended) or the cheaper 4WD side-rocker?
2. **Budget:** are you comfortable with a staged v1 of about $1.1–1.6k, or should v1 be held near $900?
3. **Environment** (for the Milestone 1 targets): are there stairs or drop-offs in the house? What outdoor
   surfaces (lawn height, gravel, curbs)? How large an area should one mission cover?
4. **Workshop:** what tools do you have for electronics (soldering, crimping) and for cutting and drilling aluminium?

**Next milestone (1): capabilities and performance targets.** Lock the numbers in §2, define the test
environments, and write the acceptance tests each later milestone must pass.
