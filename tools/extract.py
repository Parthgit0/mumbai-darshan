"""Overpass answer (out body geom) -> the plain lists tools/build_map.py reads. usage: extract.py raw.json out.pkl [south,west,north,east]"""
import sys, json, pickle
from shapely.geometry import LineString, Polygon, box
from shapely.ops import linemerge, polygonize, unary_union
src, out = sys.argv[1:3]; BOX = [float(v) for v in sys.argv[3].split(',')] if len(sys.argv) > 3 else (18.9085, 72.8125, 18.9475, 72.8455); D = json.load(open(src))['elements']
KEYS = ('building', 'building:part', 'natural', 'waterway', 'leisure', 'landuse', 'man_made', 'amenity', 'tourism', 'place', 'highway')
nodes, ways, areas, coast, inrel = [], [], [], [], set()
def ring(g): return [(p['lon'], p['lat']) for p in g]
for e in D:
    t = e.get('tags', {})
    if e['type'] == 'node': nodes.append((e['id'], e['lon'], e['lat'], t)); continue
    if e['type'] == 'way':
        p = ring(e['geometry'])
        if t.get('natural') == 'coastline': coast.append(LineString(p)); continue
        if any(k in t for k in ('highway', 'waterway', 'barrier', 'railway')): ways.append((e['id'], t, p, e['nodes']))
        if e['nodes'][0] == e['nodes'][-1] and len(p) > 3 and any(k in t for k in KEYS) and not ('highway' in t and t.get('area') != 'yes' and t['highway'] != 'pedestrian'): areas.append((e['id'], True, t, [(p, [])]))
        continue
    o = [LineString(ring(m['geometry'])) for m in e['members'] if m.get('geometry') and m['role'] in ('outer', '')]; i = [LineString(ring(m['geometry'])) for m in e['members'] if m.get('geometry') and m['role'] == 'inner']
    O = list(polygonize(unary_union(o))); I = list(polygonize(unary_union(i))) if i else []
    rings = [(list(a.exterior.coords), [list(b.exterior.coords) for b in I if a.contains(b.representative_point())]) for a in O]
    if rings: areas.append((e['id'], False, t, rings))
S, W, N, E = BOX; B = box(W, S, E, N)
line = unary_union([*([linemerge(coast) if len(coast) > 1 else coast[0]] if coast else []), B.exterior]); land = 0
for p in polygonize(line):
    c = p.representative_point(); 
    # the coast has land on its left: a point just right of any coast piece on this polygon's edge is sea
    sea = None
    for l in coast:
        for (x0, y0), (x1, y1) in zip(l.coords, l.coords[1:]):
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2; d = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** .5 or 1; q = LineString([(mx, my), (mx + (y1 - y0) / d * 2e-6, my - (x1 - x0) / d * 2e-6)]).coords[1]
            from shapely.geometry import Point
            if p.contains(Point(q)): sea = True; break
            q = (2 * mx - q[0], 2 * my - q[1])
            if p.contains(Point(q)): sea = False; break
        if sea is not None: break
    print('piece', round(c.x, 4), round(c.y, 4), 'area', round(p.area * 1.17e10 / 1e6, 2), 'km2 sea', sea)
    if sea: areas.append((1, True, {'natural': 'water', 'water': 'river', 'tidal': 'yes', 'name': 'Arabian Sea'}, [(list(p.exterior.coords), [list(i.coords) for i in p.interiors])]))
pickle.dump(dict(nodes=nodes, ways=ways, areas=areas), open(out, 'wb')); print(len(nodes), len(ways), len(areas), 'coast', len(coast))
