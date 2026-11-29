"""Optional slice check with the PrusaSlicer CLI (if installed): filament, time, warnings."""

import os
import re
import shutil
import subprocess


def slice_check(stl_paths, ini, workdir, extra=None):
    exe = shutil.which("prusa-slicer")
    if not exe:
        return None
    os.makedirs(workdir, exist_ok=True)
    rows = []
    for p in stl_paths:
        out = os.path.join(workdir, os.path.basename(p)[:-4] + ".gcode")
        cmd = [exe, "--export-gcode", "--load", ini, "--center", "128,128"] + (extra or []) + ["-o", out, p]
        r = subprocess.run(cmd,
                           capture_output=True, text=True, timeout=600)
        log = (r.stdout + r.stderr).strip()
        row = dict(file=os.path.basename(p), ok=r.returncode == 0 and os.path.exists(out), log=log[-600:])
        if row["ok"]:
            txt = open(out, errors="ignore").read()
            g = re.search(r"; filament used \[g\] = ([\d.]+)", txt)
            mm = re.search(r"; filament used \[mm\] = ([\d.]+)", txt)
            t = re.search(r"; estimated printing time \(normal mode\) = (.+)", txt)
            layers = len(re.findall(r"^;LAYER_CHANGE", txt, flags=re.M))
            row.update(grams=float(g.group(1)) if g else None, metres=float(mm.group(1)) / 1000 if mm else None,
                       time=t.group(1).strip() if t else None, layers=layers,
                       warnings=[l.strip() for l in log.splitlines()
                                     if re.search(r"warning|error|issue|floating|loose|adhesion|consider", l, re.I)
                                     and not re.match(r"^\s*\d+ =>", l)])
            os.remove(out)
        rows.append(row)
    return rows
