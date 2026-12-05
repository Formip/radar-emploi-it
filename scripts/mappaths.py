import json, math, sys
g = json.load(open(sys.argv[1])); K = 62; C = math.cos(math.radians(46.5))
def pt(lon, lat): return ((lon + 5.3) * C * K, (51.2 - lat) * K)
def ring(r):
    out = []; last = None
    for lon, lat in r:
        x, y = pt(lon, lat)
        if last is None or abs(x - last[0]) + abs(y - last[1]) > 0.9:
            out.append((x, y)); last = (x, y)
    if len(out) < 3: return ""
    return "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in out) + "Z"
res = {}
for f in g["features"]:
    geom = f["geometry"]; polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    d = "".join(ring(p[0]) for p in polys)
    res[f["properties"]["code"]] = [f["properties"]["nom"], d]
json.dump(res, open(sys.argv[2], "w"), ensure_ascii=False, separators=(",", ":"))
xs = [float(v) for _, d in res.values() for v in d.replace("M", " ").replace("L", " ").replace("Z", " ").replace(",", " ").split()]
print(len(res), "size", len(json.dumps(res)), "maxx", max(xs[0::2]), "maxy", max(xs[1::2]))
