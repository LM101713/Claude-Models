"""Concept B: how far the closed roof must bridge over the cavity when printed in one piece."""
import shapely
from shapely.geometry import Point
from plan_b import frame, outline
from params import B

ch, _ = frame()
hub, pin = Point(0, 0).buffer(4.8), Point(*B.HINGE).buffer(3.1)
cav = outline().difference(shapely.union_all([ch, hub, pin]))
for name, box in dict(slider=(-36, -20, -13, 10), wheel=(-13, -13, 12.6, 10), key=(12.6, -20, 34, 10)).items():
    z = cav.intersection(shapely.box(*box))
    z = max(z.geoms, key=lambda g: g.area) if hasattr(z, "geoms") else z
    c = shapely.maximum_inscribed_circle(z, tolerance=0.05)
    print(f"{name:7s} largest clear circle {2 * c.length:5.1f} mm at ({c.coords[0][0]:.0f}, {c.coords[0][1]:.0f})")
