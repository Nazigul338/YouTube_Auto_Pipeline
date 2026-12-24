"""Cut big lakes out of the painted map (else the Great Lakes look like green land) and drop trees that stand in them.
python3 add_lakes.py <land.geojson> <trees.json> <ne_50m_lakes.geojson>   (run once per project; Natural Earth, public domain)"""
import json, sys
import numpy as np
from shapely import contains_xy
from shapely.geometry import Polygon, shape
from shapely.ops import unary_union
from shapely.validation import make_valid

land, trees, lakes = sys.argv[1:4]
L = json.load(open(land))
K = [k for k in (make_valid(shape(f["geometry"])) for f in json.load(open(lakes))["features"]) if k.area > .45]
cw = lambda c: sum((a[0] - b[0]) * (a[1] + b[1]) for a, b in zip(c, c[1:])) > 0
n = 0
for f in L["features"]:
    g = f["geometry"]
    for p in [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]:
        x, outer = [q[0] for q in p[0]], Polygon(p[0]).buffer(0)
        for k in K:
            if min(x) < k.bounds[0] and max(x) > k.bounds[2] and outer.contains(k.representative_point()):
                for q in getattr(k, "geoms", [k]):
                    if q.geom_type == "Polygon":
                        r = [list(c[:2]) for c in q.exterior.coords]
                        p.append(r[::-1] if cw(r) == cw(p[0]) else r); n += 1  # opposite winding = hole
json.dump(L, open(land, "w"))
T = json.load(open(trees)); a = np.array([t or [0, 0] for t in T], float)
m = contains_xy(unary_union(K).buffer(.05), a[:, 0] / 1920 * 360, np.degrees(np.arctan(np.sinh(np.radians(-a[:, 1] / 1920 * 360)))))
json.dump([None if q else t for t, q in zip(T, m)], open(trees, "w"), separators=(",", ":"))
print(n, "lakes,", int(m.sum()), "trees removed")
