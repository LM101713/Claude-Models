#!/usr/bin/env python3
"""
Join the frames from `python the_flip.py --film` into renders/FL05_opening.mp4 and .gif: open,
pause, close, pause. Needs ffmpeg. The closing half is the opening half played backwards.

    python tools/make_film.py
"""

import glob
import os
import subprocess
import tempfile

R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "renders")
fr = sorted(glob.glob(os.path.join(R, "_film", "f*.png")))
assert fr, "no frames: run the_flip.py --film first"
seq = [fr[0]] * 12 + fr + [fr[-1]] * 40 + fr[::-1] + [fr[0]] * 12
with tempfile.TemporaryDirectory() as t:
    for i, f in enumerate(seq):
        os.symlink(f, os.path.join(t, f"{i:04d}.png"))
    src = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(t, "%04d.png")]
    subprocess.run([*src, "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    os.path.join(R, "FL05_opening.mp4")], check=True)
    subprocess.run([*src, "-vf", "fps=15,scale=640:-1:flags=lanczos,split[a][b];[a]palettegen=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4",
                    os.path.join(R, "FL05_opening.gif")], check=True)
print(f"{len(seq) / 30:.1f} s film written")
