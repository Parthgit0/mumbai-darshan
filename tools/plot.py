"""Outlines of named things in game metres. plot.py osm.pkl id [id...]"""
import sys, os, pickle, math
LAT0, LON0 = dict(colaba=(18.9265, 72.8315), bandra=(19.0470, 72.8225))[os.environ.get("PART", "colaba")]; KX, KZ = math.cos(math.radians(LAT0)) * 111320.0, 111260.0
d = pickle.load(open(sys.argv[1], 'rb')); ids = set(map(int, sys.argv[2:]))
for a in d['areas']:
    if a[0] in ids:
        P = [((x - LON0) * KX, -(y - LAT0) * KZ) for x, y in a[3][0][0]]; cx, cz = sum(p[0] for p in P[:-1]) / (len(P) - 1), sum(p[1] for p in P[:-1]) / (len(P) - 1)
        print(a[0], a[2].get('name', '')[:30], 'lat/lon %.6f %.6f' % (LAT0 - cz / KZ, LON0 + cx / KX), a[2].get('building:levels'), [(round(x - cx, 1), round(z - cz, 1)) for x, z in P[:-1]])
