"""
Measures the exported Mini as a printer receives it (STL and 3MF re-read from disk). Writes models/checks.json.

    python check.py
"""
import importlib.util
import json

from spikeroll_mini import HERE, MINI, NAME

spec = importlib.util.spec_from_file_location("check_v2", f"{HERE}/../spikeroll-v2/check.py")   # same measurements as V2
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)

c.MD, c.VARIANTS = f"{HERE}/models", {NAME: MINI}
if __name__ == "__main__":
    out = c.geometry(NAME)
    json.dump(out, open(f"{HERE}/models/checks.json", "w"), indent=1); print(json.dumps(out, indent=1))
