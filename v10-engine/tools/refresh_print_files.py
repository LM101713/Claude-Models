"""Copy the current plate files into PRINT_THIS_FIRST/ under their NEXT_... names, so a print
file there can never be older than the design. Run after tools/plates.py.

    python tools/refresh_print_files.py

Parts that are ALREADY PRINTED for engine #1 keep working as they are: a refreshed file only
matters the next time that plate is printed.
"""
import filecmp
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "stl", "plates")
DST = os.path.join(ROOT, "PRINT_THIS_FIRST")

# PRINT_THIS_FIRST name (without NEXT_ and .3mf) -> plate in stl/plates
FILES = {
    "C2_insert_leadin_test_LAYER_0.20mm": "C2_insert_leadin",
    "F2t_valve_cover_test_LAYER_0.20mm": "F2t_valve_cover_test",
    "F7_oil_pan_LAYER_0.20mm": "F7_pan",
    "F8b_pan_floor_panel_LAYER_0.28mm": "F8b_pan_panel",
    "M1_crank_LAYER_0.16mm": "M1_crank",
    "M1c_crank_repair_ALL_PETG_LAYER_0.16mm": "M1c_crank_repair_all",
    "M1d_front_shaft_steel_core_PETG_LAYER_0.16mm": "M1d_front_shaft",
    "M2_rods_pins_rings_LAYER_0.12mm": "M2_rods_pins",
    "M2b_rods_LAYER_0.12mm": "M2b_rods",
    "M2c_crankpins_LAYER_0.12mm": "M2c_crankpins",
    "M3_pistons_LAYER_0.16mm": "M3_pistons",
    "M4_bank_head_LAYER_0.20mm": "M4_bank_head",
    "M5_crankcase_LAYER_0.20mm": "M5_crankcase",
    "M6_beam_end_plates_LAYER_0.28mm": "M6_beam_plates",
    "M7_bank_head_B_LAYER_0.20mm": "M7_bank_head_B",
}


def main():
    changed = []
    for dst_name, plate in FILES.items():
        src = os.path.join(SRC, plate + ".3mf")
        dst = os.path.join(DST, f"NEXT_{dst_name}.3mf")
        if not os.path.exists(src):
            raise SystemExit(f"missing plate {src}: run tools/plates.py first")
        if not os.path.exists(dst) or not filecmp.cmp(src, dst, shallow=False):
            shutil.copyfile(src, dst)
            changed.append(dst_name)
    print(f"PRINT_THIS_FIRST: {len(FILES)} plate files current, {len(changed)} refreshed")
    for c in changed:
        print("  refreshed", c)


if __name__ == "__main__":
    main()
