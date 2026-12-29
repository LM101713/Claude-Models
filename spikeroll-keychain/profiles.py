"""
Slices the keychain with Bambu Studio's own presets, one ready-made project per printer in profiles/.

    python profiles.py BAMBU_STUDIO_DIR      (the folder holding bin/ and share/BambuStudio)
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("slicing", f"{HERE}/../spikeroll-v2/slicing.py")
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)

# 10 top layers = a 2 mm solid deck under the loop
CHANGES = {**p.CHANGES, "sparse_infill_density": "10%", "top_shell_layers": "10"}

if __name__ == "__main__":
    p.run(sys.argv[1], HERE, "SpikeRoll_Keychain", "SpikeRoll Keychain", CHANGES)
