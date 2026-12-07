#!/usr/bin/env python3
"""First-pass sizing for the autonomous exploration rover (architecture stage).

Every input is listed in one place below and tagged as either
  VERIFIED   - taken from a manufacturer page or datasheet (source in the comment), or
  ASSUMPTION - an engineering estimate that a later milestone must confirm by design or test.

The models are deliberately simple (quasi-static, rigid body, Coulomb friction).
They are good enough to choose an architecture and to spot a motor that is far too
small or far too large. They are NOT a substitute for the drivetrain test in Milestone 9.

Run:  python3 rover/analysis/sizing.py
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

G = 9.81


# --------------------------------------------------------------------------- motor
@dataclass(frozen=True)
class Motor:
    name: str
    v_rated: float          # V
    rpm_free: float         # output-shaft rpm at v_rated, no load
    stall_kgcm: float       # output-shaft stall torque at v_rated (extrapolated by maker)
    stall_a: float          # stall current at v_rated
    encoder_cpr: float      # counts per MOTOR-shaft revolution (quadrature, all edges)
    ratio: float            # gearbox ratio
    motor_rpm_free: float   # motor-shaft rpm at v_rated, no load

    @property
    def stall_nm(self) -> float:
        return self.stall_kgcm * G / 100.0

    def rpm_at(self, torque_nm: float, volts: float) -> float:
        """Linear DC-motor model, scaled to supply voltage (ignores resistance change)."""
        k = volts / self.v_rated
        free, stall = self.rpm_free * k, self.stall_nm * k
        return max(0.0, free * (1.0 - torque_nm / stall))

    def amps_at(self, torque_nm: float, volts: float) -> float:
        # no-load current ignored (small for this class of motor)
        return self.stall_a * (volts / self.v_rated) * torque_nm / (self.stall_nm * volts / self.v_rated)


# VERIFIED: Pololu #4754, 70:1 Metal Gearmotor 37Dx70L mm 12V with 64 CPR Encoder (Helical Pinion):
#   150 rpm free at 12 V, 27 kg-cm and 5.5 A stall (extrapolated) at 12 V.
#   Pololu #4750 (same motor, no gearbox): 10,000 rpm free, 64 CPR encoder.
#   https://www.pololu.com/product/4754  https://www.pololu.com/product/4750
POLOLU_37D_70 = Motor("Pololu 37D 70:1 12V 64CPR", 12.0, 150.0, 27.0, 5.5, 64.0, 70.0, 10_000.0)


# --------------------------------------------------------------------------- vehicle
@dataclass
class Vehicle:
    name: str
    mass_kg: float               # ASSUMPTION
    n_driven: int
    wheel_d_m: float             # ASSUMPTION (1.9in-class crawler tyre)
    track_m: float               # wheel centre-to-centre, left-right. ASSUMPTION
    wheel_x_m: list[float]       # longitudinal wheel positions from yaw centre, one side. ASSUMPTION
    cg_height_m: float           # ASSUMPTION
    motor: Motor = POLOLU_37D_70

    @property
    def r(self) -> float:
        return self.wheel_d_m / 2.0

    @property
    def wheelbase_m(self) -> float:
        return max(self.wheel_x_m) - min(self.wheel_x_m)


# Shared environment assumptions (ASSUMPTION unless noted)
V_NOMINAL = 12.8        # LiFePO4 4S nominal (4 x 3.2 V) - chemistry fact
V_EMPTY = 12.0          # LiFePO4 4S near empty under load (~3.0 V/cell) - planning value
CRR_HARD = 0.03         # rolling resistance, rubber on hard floor
CRR_GRASS = 0.15        # rolling resistance, short dry grass
MU_LAT_CONCRETE = 0.8   # lateral sliding friction, rubber on concrete
MU_LAT_CARPET = 0.6     # lateral sliding friction, rubber on low-pile carpet
CONT_FRACTION = 0.30    # keep continuous torque <= 30 % of stall for life/heat (rule of thumb)

ROCKER_BOGIE_6WD = Vehicle(
    name="6WD rocker-bogie, skid steer",
    mass_kg=8.0, n_driven=6, wheel_d_m=0.12, track_m=0.36,
    wheel_x_m=[+0.17, 0.0, -0.17], cg_height_m=0.15,
)
ARTICULATED_4WD = Vehicle(
    name="4WD side-rocker (articulated), skid steer",
    mass_kg=7.3, n_driven=4, wheel_d_m=0.12, track_m=0.36,
    wheel_x_m=[+0.16, -0.16], cg_height_m=0.15,
)


# --------------------------------------------------------------------------- models
def grade_torque_per_wheel(v: Vehicle, grade_deg: float, crr: float) -> float:
    th = math.radians(grade_deg)
    force = v.mass_kg * G * (math.sin(th) + crr * math.cos(th))
    return force * v.r / v.n_driven


def skid_turn_torque_per_wheel(v: Vehicle, mu_lat: float, crr: float) -> float:
    """Turn in place. Conservative textbook model: every wheel slides purely sideways,
    resisting yaw with mu*N*|x|; the driven wheels supply it as thrust at +/- track/2.
    Equal normal load per wheel is assumed (rocker-bogie geometry is chosen to give that)."""
    n_per_side = len(v.wheel_x_m)
    normal = v.mass_kg * G / (2 * n_per_side)
    resist_moment = 2 * sum(mu_lat * normal * abs(x) for x in v.wheel_x_m)
    thrust_per_wheel = resist_moment / (v.n_driven * v.track_m / 2.0)
    thrust_per_wheel += crr * normal
    return thrust_per_wheel * v.r


def tip_angles_deg(v: Vehicle) -> tuple[float, float]:
    lateral = math.degrees(math.atan((v.track_m / 2) / v.cg_height_m))
    longitudinal = math.degrees(math.atan((v.wheelbase_m / 2) / v.cg_height_m))
    return lateral, longitudinal


def stopping_distance(speed: float, latency_s: float, decel: float) -> float:
    return speed * latency_s + speed ** 2 / (2 * decel)


@dataclass
class Report:
    lines: list[str] = field(default_factory=list)

    def h(self, text: str) -> None:
        self.lines += ["", text, "-" * len(text)]

    def row(self, label: str, value: str) -> None:
        self.lines.append(f"  {label:<52} {value}")

    def __str__(self) -> str:
        return "\n".join(self.lines)


def analyse(v: Vehicle, rep: Report) -> dict[str, float]:
    m = v.motor
    out: dict[str, float] = {}
    rep.h(f"{v.name}  ({v.mass_kg:.1f} kg, {v.n_driven} driven, {v.wheel_d_m*1000:.0f} mm wheels)")
    rep.row("Motor", m.name)
    rep.row("Stall torque @12 V", f"{m.stall_nm:.2f} N*m  ({m.stall_kgcm:.0f} kg*cm)")
    cont = CONT_FRACTION * m.stall_nm
    rep.row(f"Continuous budget ({CONT_FRACTION:.0%} of stall)", f"{cont:.2f} N*m per wheel")

    cases = [
        ("Level, hard floor", grade_torque_per_wheel(v, 0, CRR_HARD)),
        ("Level, short grass", grade_torque_per_wheel(v, 0, CRR_GRASS)),
        ("20 deg grade, grass", grade_torque_per_wheel(v, 20, CRR_GRASS)),
        ("30 deg grade, hard (short burst)", grade_torque_per_wheel(v, 30, CRR_HARD)),
        ("Turn in place, carpet", skid_turn_torque_per_wheel(v, MU_LAT_CARPET, CRR_HARD)),
        ("Turn in place, concrete", skid_turn_torque_per_wheel(v, MU_LAT_CONCRETE, CRR_HARD)),
    ]
    for label, tq in cases:
        pct = tq / m.stall_nm
        rpm = m.rpm_at(tq, V_EMPTY)
        speed = rpm * math.pi * v.wheel_d_m / 60.0
        amps = m.amps_at(tq, V_EMPTY) * v.n_driven
        flag = "ok" if tq <= cont else ("SHORT BURST ONLY" if pct < 0.6 else "TOO CLOSE TO STALL")
        rep.row(label, f"{tq:.2f} N*m/wheel = {pct:5.1%} stall, {speed:4.2f} m/s @{V_EMPTY:.0f} V, "
                       f"~{amps:4.1f} A total  [{flag}]")
        out[label] = pct

    free_speed = m.rpm_at(0, V_NOMINAL) * math.pi * v.wheel_d_m / 60.0
    rep.row("Free speed @12.8 V (no load, upper bound)", f"{free_speed:.2f} m/s")
    out["free_speed"] = free_speed

    stall_total = m.stall_a * (V_NOMINAL / m.v_rated) * v.n_driven
    rep.row("All motors stalled @12.8 V (fuse/BMS sizing)", f"{stall_total:.0f} A")
    out["stall_total_a"] = stall_total

    lat, lon = tip_angles_deg(v)
    rep.row("Static tip-over angle, lateral / longitudinal", f"{lat:.0f} deg / {lon:.0f} deg")
    rep.row("Wheelbase / track ratio (skid steer wants <= ~1.0)", f"{v.wheelbase_m / v.track_m:.2f}")
    out["tip_lat"], out["tip_lon"] = lat, lon

    counts_per_wheel_rev = m.encoder_cpr * m.ratio
    mm_per_count = math.pi * v.wheel_d_m * 1000 / counts_per_wheel_rev
    edge_rate = m.motor_rpm_free * (V_NOMINAL / m.v_rated) / 60.0 * m.encoder_cpr
    rep.row("Encoder counts per wheel revolution", f"{counts_per_wheel_rev:.0f}  ({mm_per_count:.3f} mm/count)")
    rep.row("Peak encoder edge rate per motor @12.8 V", f"{edge_rate/1000:.1f} k edges/s")
    rep.row("Encoder channels the MCU must count", f"{v.n_driven} quadrature pairs ({2*v.n_driven} pins)")
    return out


def power_budget(rep: Report) -> None:
    rep.h("Energy budget (all ASSUMPTION - measure on the bench in Milestone 9)")
    loads = {
        "Raspberry Pi 5 running SLAM + Nav2": 7.0,
        "2D LiDAR (DTOF class)": 1.5,
        "MCU, IMU, cliff ToF sensors, drivers idle": 2.0,
        "Camera (stage 2)": 1.5,
        "DC-DC conversion losses (~88 %)": 1.6,
    }
    for k, w in loads.items():
        rep.row(k, f"{w:.1f} W")
    base = sum(loads.values())
    rep.row("Electronics subtotal", f"{base:.1f} W")
    pack_wh = 12.8 * 6.0
    usable = pack_wh * 0.85
    rep.row("Pack: LiFePO4 4S 6 Ah (nominal / ~85 % usable)", f"{pack_wh:.0f} Wh / {usable:.0f} Wh")
    for label, drive_w, duty in [("Indoor exploring, 50 % moving", 20.0, 0.5),
                                 ("Outdoor grass, 70 % moving", 45.0, 0.7)]:
        avg = base + drive_w * duty
        rep.row(f"{label} (drive {drive_w:.0f} W while moving)", f"avg {avg:.0f} W -> {usable/avg*60:.0f} min")


def cliff_geometry(rep: Report) -> None:
    rep.h("Cliff-sensor look-ahead (ASSUMPTION: 60 ms detect-to-brake latency, 1.0 m/s^2 decel)")
    for speed in (0.3, 0.5, 0.8):
        d = stopping_distance(speed, 0.06, 1.0)
        rep.row(f"Stopping distance at {speed:.1f} m/s", f"{d*1000:.0f} mm  -> sensor must see "
                                                       f">= {d*1000 + 30:.0f} mm ahead of tyre contact")


def main() -> None:
    rep = Report()
    rep.lines.append("ROVER ARCHITECTURE SIZING - first pass (see docstring for model limits)")
    a = analyse(ROCKER_BOGIE_6WD, rep)
    b = analyse(ARTICULATED_4WD, rep)
    power_budget(rep)
    cliff_geometry(rep)
    print(rep)

    # Self-checks: catch arithmetic or unit slips in the models above.
    assert abs(POLOLU_37D_70.stall_nm - 2.648) < 0.01
    assert abs(grade_torque_per_wheel(ROCKER_BOGIE_6WD, 0, 0.0)) < 1e-12
    assert 0.9 < a["free_speed"] < 1.1                      # 150 rpm * 12.8/12 * pi * 0.12 / 60
    assert a["Turn in place, concrete"] < b["Turn in place, concrete"]  # middle wheels add no yaw moment
    assert stopping_distance(0.5, 0.0, 1.0) == 0.125
    print("\nself-checks passed")


if __name__ == "__main__":
    main()
