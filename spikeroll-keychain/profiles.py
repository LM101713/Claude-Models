"""
Slices the keychain with Bambu Studio's own presets, one ready-made project per printer in profiles/.

    python profiles.py BAMBU_STUDIO_DIR      (the folder holding bin/ and share/BambuStudio)
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("slicing", f"{HERE}/../spikeroll-mini/profiles.py")
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)

# 0.24 mm layers: on a part this small every layer waits about 6 s to cool, so fewer layers is what saves time
PROCESS = {"A1": "0.24mm Draft @BBL A1", "A1_mini": "0.24mm Draft @BBL A1M", "P1S": "0.24mm Draft @BBL X1C", "H2C": "0.24mm Standard @BBL H2C"}
p.PRINTERS = {k: (m, PROCESS[k], f) for k, (m, _, f) in p.PRINTERS.items()}
# 8 top layers = a 1.9 mm solid deck under the loop
CHANGES = {**p.CHANGES, "top_shell_layers": "8"}

if __name__ == "__main__":
    p.run(sys.argv[1], HERE, "SpikeRoll_Keychain", "SpikeRoll Keychain", CHANGES)
