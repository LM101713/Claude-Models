"""
Slices SpikeRoll V2 with Bambu Studio's own 0.20 mm Standard presets, 10 % infill, one project per printer in profiles/.

    python profiles.py BAMBU_STUDIO_DIR      (the folder holding bin/ and share/BambuStudio)
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("slicing", f"{HERE}/../spikeroll-mini/profiles.py")
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)

if __name__ == "__main__":
    p.run(sys.argv[1], HERE, "SpikeRoll_V2", "SpikeRoll V2", {**p.CHANGES, "sparse_infill_density": "10%"})      # 10 % saves about 9 minutes on an A1
