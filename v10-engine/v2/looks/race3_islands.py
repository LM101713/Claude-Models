"""Does anything in the stock car set start printing in mid-air? Same test as easy3_islands.py.

    python3.13 v2/looks/race3_islands.py
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "tools"), os.path.dirname(HERE)]
import easy3_islands as EI  # noqa: E402
import meshlib as ML  # noqa: E402

REAL = ML.solid


def look(p):
    ML.solid = lambda f: REAL(f if p.get("from_easy") else f.replace(os.sep + "easy" + os.sep, os.sep + "race" + os.sep))
    return EI.look(p)


if __name__ == "__main__":
    ps = [p for p in json.load(open(os.path.join(HERE, "race", "race.json")))["parts"] if p.get("print")]
    bad = 0
    with ProcessPoolExecutor(3) as ex:
        for no, t, first, top, air, wide in ex.map(look, ps):
            bad += len(air)
            print(f"{no:4s} {t:34s} bed {first:6d} mm2, {top:3d} high, starts in air: {len(air)} {sorted(air, reverse=True)[:4]}, wide flat over nothing: {wide[:4]}", flush=True)
    print("nothing starts in mid-air" if not bad else f"{bad} starts in mid-air")
