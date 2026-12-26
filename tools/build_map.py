"""OSM + Overture + TfL docks -> compact binary world for the browser.
usage: PART=colaba|bandra|bazaar|malabar build_map.py osm.pkl - - public/data/<part>
World axes: x = metres east, z = metres south of the origin (Trafalgar Square). y is up, streets sit at y=0.
"""
import base64
import sys, json, math, pickle, time, re, os, hashlib
from collections import defaultdict, Counter
from multiprocessing import Pool
import numpy as np, shapely
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, box, MultiLineString
from shapely.ops import unary_union, linemerge
from shapely.strtree import STRtree
from shapely import affinity
import mapbox_earcut as earcut

PART = os.environ.get('PART', 'colaba')
LINK = 'Bandra–Worli Sea Link'
# What differs from one part of the city to the next. `area` is the outline you can ride in (lat, lon); origins are repeated in src/data.js.
CFG = dict(
    colaba=dict(origin=(18.9265, 72.8315), around=250, area=None, ids=(28845634, 28846517, 1466720480, 206808196, 54224655),
                leafy=('Oval', 'Karve', 'Karmaveer', 'Wodehouse', 'Nathalal', 'Merewether', 'Garden', 'Mereweather', 'Ramchandani', 'Mahakavi', 'Bhagat Singh', 'Madame Cama', 'Mahatma Gandhi', 'K B Patil', 'Bhaurao', 'Dinshaw', 'Vaccha', 'Veer Nariman')),
    bandra=dict(origin=(19.0470, 72.8225), around=110, ids=(281241933, 654567861, 74143794, 192598442),
                area=((19.0172, 72.8110), (19.0172, 72.8138), (19.0376, 72.8191), (19.0402, 72.8212), (19.0412, 72.8240), (19.0436, 72.8290), (19.0462, 72.8318), (19.0580, 72.8318), (19.0580, 72.8218), (19.0520, 72.8198), (19.0470, 72.8180), (19.0410, 72.8163), (19.0376, 72.8160)),
                leafy=('Hill Road', 'Mount Mary', 'Kane', 'Perry', 'St', 'Pali', 'Carmel', 'Pereira', 'Bullock', 'D’Monte', 'Peter Dias', 'Rebello', 'K C'), sea=14.0),
    bazaar=dict(origin=(18.9465, 72.8340), around=130, ids=(107441517, 18045768, 207280998, 57679754, 57679785, 207538307, 207538309, 89124826, 42942995),
                area=((18.9379, 72.8292), (18.9379, 72.8384), (18.9490, 72.8384), (18.9562, 72.8378), (18.9562, 72.8292)),
                leafy=('Dadabhai', 'Tilak', 'Mahatma', 'Corporation', 'Badaruddin', 'Walchand', 'Saint George', 'Oxford', 'Karve'), bare=.05),
    malabar=dict(origin=(18.9525, 72.8035), around=170, ids=(353200932, 39838856, 236185640), seaview=4200, hub='Walkeshwar Road',
                area=((18.9437, 72.7903), (18.9437, 72.7985), (18.9470, 72.8010), (18.9500, 72.8060), (18.9500, 72.8172), (18.9606, 72.8172), (18.9606, 72.7950), (18.9520, 72.7903)),
                leafy=('Road', 'Marg', 'Lane'), bare=.6))[PART]
LAT0, LON0 = CFG['origin']
KX, KZ = math.cos(math.radians(LAT0)) * 111320.0, 111260.0
BOXES = ((18.9165, 72.8250, 18.9365, 72.8385),)   # Colaba and Fort: from Colaba Market to Flora Fountain
S, W, N, E = 18.9165, 72.8250, 18.9365, 72.8385
TILE = 256.0
T0 = time.time()
def log(*a): print('%5.1fs' % (time.time() - T0), *a, flush=True)
def P(lon, lat): return ((lon - LON0) * KX, -(lat - LAT0) * KZ)
def PL(pts): return [P(a, b) for a, b in pts]
X0, Z0 = P(W, N); X1, Z1 = P(E, S)
AREA = Polygon([P(b, a) for a, b in CFG['area']]) if CFG['area'] else unary_union([box(*P(w, n), *P(e, s)) for s, w, n, e in BOXES])
if CFG['area']: X0, Z0, X1, Z1 = AREA.bounds
EDGE = AREA.buffer(100, join_style=2)   # the detailed ground stops here; beyond it lies the ground of tools/horizon.py

def num(v, d=None):
    if v is None: return d
    m = re.match(r'\s*(-?\d+(\.\d+)?)', str(v))
    if not m: return d
    f = float(m.group(1))
    if "'" in str(v) or 'ft' in str(v): f *= 0.3048
    return f
def rnd(i, k=0):
    return int(hashlib.md5(f'{i}:{k}'.encode()).hexdigest()[:8], 16) / 0xffffffff

def area_poly(a):
    out = []
    for o, inn in a[3]:
        if len(o) < 4: continue
        p = Polygon(PL(o), [PL(i) for i in inn if len(i) >= 4])
        if not p.is_valid: p = p.buffer(0)
        if not p.is_empty: out.append(p)
    return unary_union(out) if len(out) != 1 else out[0]
def polys(g):
    if g.is_empty: return []
    if g.geom_type == 'Polygon': return [g]
    return [p for q in getattr(g, 'geoms', []) for p in polys(q)]
def lines(g):
    if g.is_empty: return []
    if g.geom_type in ('LineString', 'LinearRing'): return [g]
    return [p for q in getattr(g, 'geoms', []) for p in lines(q)]

ROADW = dict(motorway=(16, 16), motorway_link=(7, 9), trunk=(7, 13), primary=(7, 12), secondary=(6.6, 10.5), tertiary=(6.2, 9), unclassified=(5.2, 7.6), residential=(5, 7.2),
             living_street=(4.4, 5.5), service=(3.6, 4.2), trunk_link=(5, 8), primary_link=(5, 8), secondary_link=(5, 7), tertiary_link=(5, 7), road=(5, 7))
RANK = {'motorway': 0} | {k: i for i, k in enumerate(['trunk', 'primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'living_street', 'service', 'pedestrian', 'cycleway', 'footway', 'path'])}
def way_width(t):
    if t['highway'] == 'motorway': return 16.0, True
    a, b = ROADW[t['highway']]
    one = t.get('oneway') in ('yes', '1', '-1', 'true') or t.get('junction') == 'roundabout'
    w = a if one else b
    ln = num(t.get('lanes'))
    if ln: w = max(w * .8, min(ln * 3.15 + .5, 17))
    ww = num(t.get('width'))
    if ww and 3 < ww < 22: w = ww
    return w, one
def tunnel(t): return t.get('tunnel') in ('yes', 'culvert') or (num(t.get('layer'), 0) or 0) < 0 or t.get('indoor') == 'yes' or t.get('level', '0').startswith('-')

MAT = dict(stock=0, red=1, stucco=2, portland=3, glass=4, concrete=5, plain=6, metal=7, lead=8)
COLN = dict(white='#e8e6df', black='#2a2a2c', brown='#6d5039', red='#8e3b2e', yellow='#c9a869', grey='#8d8f91', gray='#8d8f91', beige='#d6c7a5', green='#5d7a63', blue='#5c7f9c',
            silver='#b4b9bd', cream='#e9dfc6', orange='#b9683e', gold='#c9a13a', lightgrey='#b9bbbb', darkgrey='#55585a', lightgray='#b9bbbb', darkgray='#55585a', sandstone='#cbb488', tan='#c8ad80')
def colour(v):
    if not v: return None
    v = v.strip().lower().split(';')[0]
    v = COLN.get(v, v)
    if re.match(r'^#[0-9a-f]{6}$', v): return int(v[1:], 16)
    if re.match(r'^#[0-9a-f]{3}$', v): return int(''.join(c * 2 for c in v[1:]), 16)
    return None
ROOFS = {'flat': 0, 'gabled': 1, 'hipped': 2, 'pyramidal': 3, 'dome': 4, 'skillion': 5, 'round': 6, 'mansard': 7, 'gambrel': 7, 'onion': 8, 'cone': 3, 'half-hipped': 2, 'conical': 3, 'saltbox': 1}

# ---------------------------------------------------------------- tile worker
G = {}
def init(d): G.update(d)
def tri(poly, ox, oz):
    vs, ix = [], []
    base = 0
    for p in polys(poly):
        if p.area < .02: continue
        rings = [np.asarray(p.exterior.coords)[:-1, :2]] + [np.asarray(i.coords)[:-1, :2] for i in p.interiors]
        v = np.concatenate(rings); ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
        t = earcut.triangulate_float64(v, ends)
        if not len(t): continue
        t = np.asarray(t, np.uint32).reshape(-1, 3)
        a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        cr = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        t[cr > 0] = t[cr > 0][:, ::-1]     # face up in a y-up, z-south frame
        vs.append(np.round((v - [ox, oz]) * 100 + 2000).clip(0, 65535).astype(np.uint16)); ix.append(t + base); base += len(v)
    if not vs: return np.zeros((0, 2), np.uint16), np.zeros(0, np.uint32)
    return np.concatenate(vs), np.concatenate(ix).ravel().astype(np.uint32)
def near(key, b):
    tr, gs = G[key]
    return [gs[i] for i in tr.query(b)]
GRID = [.01]
def clean(g):
    """snap to a 1 cm grid: keeps GEOS away from near-degenerate slivers"""
    g = shapely.set_precision(g if g.is_valid else shapely.make_valid(g), GRID[0]); p = polys(g)
    return Polygon() if not p else p[0] if len(p) == 1 else g if g.geom_type == 'MultiPolygon' else unary_union(p)
def buf(g, d, **k):
    """buffer, falling back to round joins when GEOS cannot close a mitred ring"""
    for kw in (k, dict(join_style=1, quad_segs=2), dict(join_style=3)):
        try: return g.buffer(d, **kw)
        except shapely.errors.GEOSException: g = shapely.set_precision(g, .02)
    return unary_union([p.buffer(d, quad_segs=1) for p in polys(g)])
def tile(job):
    tx, tz = job
    b = box(tx * TILE, tz * TILE, (tx + 1) * TILE, (tz + 1) * TILE); big = b.buffer(12, join_style=2); b = b.intersection(EDGE)
    U = lambda k: clean(unary_union([g.intersection(big) for g in near(k, big)])) if G[k][1] else Polygon()
    bld = U('bld'); water = U('water'); bridge = U('bridge')
    solid = clean(big.difference(water).union(bridge))
    road = clean(U('roads').difference(bld.buffer(1.5, join_style=2)).union(U('passages')).intersection(solid))
    road = clean(buf(buf(buf(road, -.5, quad_segs=3), 1.1, quad_segs=3), -.6, quad_segs=3).simplify(.06))
    # fill slivers of pavement that would be too thin to read as kerb
    pav = clean(solid.difference(road))
    pav = clean(buf(buf(pav, -.45, join_style=2), .45, join_style=2)).intersection(solid)
    road = solid.difference(pav)
    paths = U('paths')
    road = clean(road); grass = U('grass').difference(U('hard')).difference(clean(road.buffer(.9))).difference(paths).intersection(solid).difference(bridge); grass = clean(grass.simplify(.08))
    gravel = paths.intersection(U('grass')).difference(road).intersection(solid)
    pave = pav.difference(grass).difference(gravel)
    ox, oz = tx * TILE, tz * TILE
    out = {}
    for k, g in dict(road=road, pave=pave, grass=grass, gravel=gravel).items():
        out[k] = tri(g.intersection(b), ox, oz)
    kerb = [np.asarray(l.coords, np.float32) for l in lines(LineString() if road.is_empty else road.boundary.intersection(b) if water.is_empty else road.boundary.intersection(b).difference(water.boundary.buffer(.3))) if l.length > .4]
    yel = clean(buf(clean(road.difference(U('nomark'))), -.32, join_style=2))
    yl = LineString() if yel.is_empty else yel.boundary.difference(clean(U('nomark').buffer(.6))).difference(big.boundary.buffer(1.2)).intersection(b)
    yl = [l for l in lines(yl) if len(l.coords) > 1]; yl = linemerge(MultiLineString(yl)) if len(yl) > 1 else MultiLineString(yl)
    yellow = [np.asarray(l.simplify(.05).coords, np.float32) for l in lines(yl) if l.length > 5]
    pts = []; rb = road.boundary if not road.is_empty else None
    pr = shapely.prepared.prep(road); pb = shapely.prepared.prep(bld.buffer(.3)); ps = shapely.prepared.prep(solid)
    for i, (x, z) in G['pts'].get((tx, tz), []):
        q = Point(x, z); on = pr.contains(q)
        if on:   # slide to the kerb
            c = rb.interpolate(rb.project(q)); d = c.distance(q)
            if d < 9 and d > 1e-6: x, z = c.x + (c.x - x) / d * .55, c.y + (c.y - z) / d * .55
        q = Point(x, z)
        if ps.contains(q) and not pb.contains(q) and not pr.contains(q): pts.append((i, x, z))
    return job, out, kerb, yellow, pts

def safe_tile(job):
    import traceback
    for grid in (.01, .02, .03, .05):       # a coarser snap settles the rare tile GEOS cannot close
        GRID[0] = grid
        try: return tile(job)
        except Exception: bad = traceback.format_exc()
        finally: GRID[0] = .01
    return job, bad
# ---------------------------------------------------------------- output packing
class Pack:
    def __init__(s): s.head, s.data, s.off = {}, [], 0
    def add(s, name, arr):
        arr = np.ascontiguousarray(arr); b = arr.tobytes(); pad = -len(b) % 8
        s.head[name] = [arr.dtype.name, s.off, int(arr.size)]; s.data.append(b + b'\0' * pad); s.off += len(b) + pad
    def polylines(s, name, ls, dtype=np.float32):
        s.add(name + '.at', np.cumsum([0] + [len(l) for l in ls]).astype(np.uint32))
        s.add(name + '.xy', (np.concatenate(ls) if ls else np.zeros((0, 2))).astype(dtype).ravel())
    def save(s, path, extra=None):
        h = json.dumps(dict(sections=s.head, **(extra or {})), ensure_ascii=False, separators=(',', ':')).encode()
        h += b' ' * (-(len(h) + 8) % 8)
        raw = b'LDN1' + len(h).to_bytes(4, 'little') + h + b''.join(s.data); n = 786432; open(path, 'w').write('[\n' + ',\n'.join('"' + base64.b64encode(raw[i:i + n]).decode() + '"' for i in range(0, len(raw), n)) + '\n]\n'); log(path, os.path.getsize(path) // 1024, 'KB')

def main(osm, ov, docks, outdir):
    d = pickle.load(open(osm, 'rb')); log('loaded'); os.makedirs(outdir, exist_ok=True)
    if PART == 'bandra': bandra(d)
    if PART == 'bazaar': bazaar(d)
    if PART == 'malabar': malabar(d)
    ovh = {}
    if False:
        for rec, h, nf, fc, fm, rs in duckdb.connect().execute(f"select rec,height,num_floors,facade_color,facade_material,roof_shape from '{ov}'").fetchall():
            m = re.match(r'([wr])(\d+)', rec or '')
            if m: ovh[(m.group(1) == 'w', int(m.group(2)))] = (h, nf, fc, fm, rs)
    log('overture matches', len(ovh))
    # ---- buildings
    blds, parts = [], []
    for a in d['areas']:
        t = a[2]
        isb, isp = t.get('building', 'no') not in ('no', 'construction', 'air_shaft'), t.get('building:part', 'no') != 'no'
        if not (isb or isp) or t.get('location') == 'underground' or (num(t.get('layer'), 0) or 0) < 0 : continue
        g = area_poly(a)
        if g.is_empty or not g.intersects(AREA.buffer(CFG['around'])) or g.area < 1.2: continue
        (parts if isp and not isb else blds).append((a[0], a[1], t, g))
    log('buildings', len(blds), 'parts', len(parts))
    prep = [p[3].representative_point() for p in parts]; ptree = STRtree(prep)
    poi = [(n[1], n[2], n[3]) for n in d['nodes'] if 'shop' in n[3] or n[3].get('amenity') in ('pub', 'bar', 'cafe', 'restaurant', 'fast_food', 'bank', 'pharmacy', 'theatre')]
    poi += [(*a[3][0][0][0], a[2]) for a in d['areas'] if a[3] and ('shop' in a[2] or a[2].get('amenity') in ('pub', 'cafe', 'restaurant', 'fast_food', 'theatre'))]
    ppt = [Point(P(x, y)) for x, y, _ in poi]; poitree = STRtree(ppt)
    recs = []; foot = []; names = []; nameix = {}; made = defaultdict(list)
    def nm(s):
        if not s: return 0
        if 'Upper Colaba Road' in s: s = 'Colaba Causeway'   # what everybody calls it
        if s not in nameix: nameix[s] = len(names) + 1; names.append(s)
        return nameix[s]
    def height_of(oid, isway, t, g):
        if PART == 'malabar' and Polygon([(190, -345), (950, -160), (850, 900), (400, 700)]).contains(g.centroid): return 7.5 + rnd(oid) * 4   # low, so that the bay is seen from the park as it is in life
        o = ovh.get((isway, oid)); lv = num(t.get('building:levels')) or (o and o[1])
        h = num(t.get('height')) or (o and o[0])
        if h and 2 < h < 330: return h
        if lv: return lv * 3.6 + 1.6
        a = g.area; r = rnd(oid)
        if PART == 'bazaar' and CFG['old'].contains(g.centroid) and a < 420: return 8.4 + r * 3.4 if r < .2 else 11.4 + r * 7.2   # shop below, three or four floors of rooms above
        if a < 30: return 3.2 + r
        k = t.get('building')
        if k in ('garage', 'garages', 'shed', 'kiosk', 'roof', 'service'): return 3.4
        if k in ('church', 'chapel'): return 13
        if PART == 'malabar' and a > 170: return 13 + r * 16 if r < .55 else 30 + (r - .55) * 120 if a > 260 else 24
        if PART == 'bandra' and CFG['village'].contains(g.centroid): return (4.6 if r < .3 else 7.6) + r * 2 if a < 260 else 10 + r * 6
        if PART == 'bandra' and g.centroid.distance(Point(P(72.82250, 19.04655))) < 120: return 6 + r * 7   # low houses round the church, so that it is seen
        if PART == 'bandra' and a > 200: return 14 + r * 12 if r < .72 else 26 + (r - .72) * 110
        return (7.4 if r < .3 else 11) + r if a < 90 else (11.5 + r * 7) if a < 260 else (15 + r * 6) if a < 1500 else 16 + r * 8
    def material(oid, t, g, h, cx, cz, o, landmark):
        c = colour(t.get('building:colour') or t.get('building:facade:colour') or (o and o[2])); m = (t.get('building:material') or (o and o[3]) or '').split(';')[0]
        r = rnd(oid, 1); k = t.get('building', 'yes')
        if m in ('glass', 'mirror'): return 4, c
        if m in ('metal', 'steel', 'copper'): return 7, c
        if m == 'brick': return (1 if (c is not None and (c >> 16) - ((c >> 8) & 255) > 55) or (c is None and r < .35) else 0), c
        if m in ('plaster', 'stucco'): return 2, c
        if m in ('stone', 'sandstone', 'limestone'): return (6 if landmark else 3), c
        if m == 'concrete': return 5, c
        if landmark or k in ('church', 'cathedral', 'chapel', 'castle', 'tower'): return 6, c
        if k in ('palace', 'civic', 'public', 'government', 'museum'): return 3, c
        if h > 45: return 5, c
        lat, lon = LAT0 - cz / KZ, LON0 + cx / KX
        if PART == 'bandra': return (2 if h < 17 or r < .35 else 5), c
        if PART == 'bazaar': return ((2 if r < .93 else 5) if CFG['old'].contains(Point(cx, cz)) else 3 if r < .66 else 2 if r < .9 else 5), c
        if k in ('office',) and g.area > 900: return (3 if r < .5 else 5), c
        if lon < 72.8287: return (2 if r < .85 else 5), c                  # the Art Deco row along the Oval, Churchgate
        if lat > 18.9265: return (3 if r < .62 else 2 if r < .88 else 5), c       # Fort and Kala Ghoda
        return (2 if r < .74 else 3 if r < .86 else 5), c                  # Colaba
    def emit(oid, t, g, h, mh, mat, col, roof, rh, rdir, use, name, seed, rcol, landmark):
        for p in polys(g):
            p = shapely.geometry.polygon.orient(p.simplify(.12 if landmark else .22), 1)
            if p.area < 1: continue
            recs.append((h, mh, rh, rdir if rdir is not None else -1, mat, -1 if col is None else col, -1 if rcol is None else rcol, roof, use, nm(name), seed, 1 if landmark else 0))
            made[oid].append(len(recs) - 1)
            foot.append([np.asarray(p.exterior.coords)[:-1]] + [np.asarray(i.coords)[:-1] for i in p.interiors if Polygon(i).area > 2])
    drive = []
    passages = []
    for w in d['ways']:
        t = w[1]; k = t.get('highway')
        if k in ROADW and not (tunnel(t) and t.get('tunnel') != 'building_passage') and t.get('area') != 'yes' and len(w[2]) > 1:
            if k == 'service' and t.get('service') in ('parking_aisle', 'drive-through', 'emergency_access'): continue
            if t.get('access') == 'no' and k == 'service': continue
            drive.append(w)
            if t.get('tunnel') == 'building_passage' or t.get('covered') == 'yes': passages.append(LineString(PL(w[2])).buffer(2.6, cap_style=2))
    ptr = STRtree(passages) if passages else None
    collide = []
    def solidify(oid, t, g, h, mh, *r):
        """cut an archway through a building where a street runs under it"""
        cut = [passages[i] for i in ptr.query(g) if passages[i].intersects(g)] if ptr and mh < 3 and h > 6.5 else []
        if cut:
            lo = g.difference(unary_union(cut).buffer(.4))
            emit(oid, t, g, h, 5.2, *r)
            r = list(r); r[2] = 0; r[3] = 0
            emit(oid, t, lo, 5.2, mh, *r); collide.append(lo)
        else:
            emit(oid, t, g, h, mh, *r)
            if mh < 2.4 and h > .9: collide.append(g)
    LM = ('cathedral', 'church', 'castle', 'abbey', 'chapel', 'tower')
    skip = 0
    if PART in ('bandra', 'bazaar', 'malabar'):   # some houses are drawn a little over the street: the street wins
        ways = [LineString(PL(w[2])).buffer(way_width(w[1])[0] / 2 + .5) for w in drive if w[1]['highway'] != 'service' and w[1].get('tunnel') != 'building_passage' and w[1].get('covered') != 'yes']; wt = STRtree(ways); cutn = 0
        for i, (oid, isway, t, g) in enumerate(blds):
            L = [ways[j] for j in wt.query(g, 'intersects')]
            if L: rest = [p for p in polys(g.difference(unary_union(L)).buffer(-.6, join_style=2).buffer(.6, join_style=2)) if p.area > 12]; blds[i] = (oid, isway, t, rest[0] if len(rest) == 1 else MultiPolygon(rest)); cutn += 1
        blds = [b for b in blds if not b[3].is_empty]; log('houses trimmed for the street', cutn)
    for oid, isway, t, g in blds:
        o = ovh.get((isway, oid)); c = g.centroid; seed = int(rnd(oid, 9) * 65535)
        idx = [i for i in ptree.query(g, 'intersects') if g.covers(prep[i])]
        cover = unary_union([parts[i][3] for i in idx]).area / g.area if idx else 0
        nmz = t.get('name', '')
        lm = t.get('building') in LM or t.get('tourism') == 'attraction' or 'historic' in t or t.get('amenity') == 'place_of_worship' or any(s in nmz for s in ('Palace of West', 'Tower Bridge', "Nelson's Col", 'Monument'))
        h = height_of(oid, isway, t, g)
        for i in idx: parts[i] = parts[i][:4] + ((t, h, lm, oid),)
        if cover > .45 or (nmz == 'London Eye'): skip += 1; continue
        near_poi = [poi[i][2] for i in poitree.query(g.buffer(.6), 'intersects')]
        use = 0; pub = None
        for q in near_poi + [t]:
            if q.get('amenity') == 'pub': use, pub = 2, q.get('name'); break
            if q.get('amenity') == 'theatre': use, pub = 3, q.get('name'); break
            if 'shop' in q or q.get('amenity') in ('cafe', 'restaurant', 'fast_food', 'bank', 'pharmacy', 'bar'): use = 1
        if t.get('building') == 'retail': use = max(use, 1)
        mat, col = material(oid, t, g, h, c.x, c.y, o, lm and t.get('building') in LM)
        rs = ROOFS.get(t.get('roof:shape') or (o and o[4]) or '', None); rh = num(t.get('roof:height'))
        if rs is None:
            rs = 0
            mr = g.minimum_rotated_rectangle; boxy = g.area / max(mr.area, 1) if mr.area else 0
            if mat in (0, 1, 2) and h < 19 and g.area < 420 and boxy > .8 and not g.interiors if g.geom_type == 'Polygon' else False:
                rs = 7 if rnd(oid, 3) < .5 else 1 if rnd(oid, 3) < .72 else 0
            if t.get('building') in ('church', 'chapel') and boxy > .6: rs = 1; rh = rh or 5
        if rs and not rh: rh = min(h * .3, 3.2 if rs == 7 else 3.4) if rs != 4 else math.sqrt(g.area / math.pi)
        solidify(oid, t, g, h, num(t.get('min_height')) or 0, mat, col, rs, rh or 0, num(t.get('roof:direction')), use, pub, seed, colour(t.get('roof:colour')), lm)
    for p in parts:
        oid, isway, t, g = p[:4]; par, ph, lm, pid = p[4] if len(p) > 4 else ({}, 12, False, oid)
        lv = num(t.get('building:levels')); h = num(t.get('height')) or (lv and lv * 3.35 + 1) or ph
        mh = num(t.get('min_height')) or ((num(t.get('building:min_level')) or 0) * 3.35)
        if mh >= h: continue
        rs = ROOFS.get(t.get('roof:shape', 'flat'), 0); rh = num(t.get('roof:height')) or ((h - mh) * (1 if rs in (3, 4, 8) and h - mh < 14 else .3) if rs else 0)
        c = g.centroid; T = dict(par); T.update(t); o = ovh.get((isway, pid))
        mat, col = material(pid, T, g, h, c.x, c.y, o, lm)
        if mat in (0, 1, 2, 3, 5) and (g.area < 26 or h - mh < 3): mat = 6; col = col if col is not None else 0xb9ad98
        n0 = len(recs)
        solidify(oid, t, g, h, mh, mat, col, rs, rh, num(t.get('roof:direction')), 0, None, int(rnd(pid, 9) * 65535), colour(t.get('roof:colour')), lm)
        made[pid] += range(n0, len(recs)) if pid != oid else []
    log('emitted', len(recs), 'replaced by parts', skip)
    # ---- water, bridges
    thames, ponds = [], []
    for a in d['areas']:
        t = a[2]
        if t.get('natural') == 'water' or t.get('waterway') in ('dock', 'riverbank'):
            g = area_poly(a)
            if not g.is_empty and g.intersects(EDGE) and not tunnel(t):
                g = g.intersection(AREA.buffer(CFG.get('seaview', 900))); (thames if g.area > 60000 and (t.get('water') == 'river' or t.get('tidal') == 'yes' or g.area > 250000) else ponds).append(g)
    river = unary_union(thames); pond = unary_union(ponds).difference(river)
    log('thames %.0f m2 ponds %.0f m2' % (river.area, pond.area))
    bridges = []; bridge_lines = []
    for a in d['areas']:
        if a[2].get('man_made') == 'bridge':
            g = area_poly(a)
            if g.intersects(river) and not any(k in a[2].get('name', '') for k in ('Rail', 'Hungerford')): bridges.append(g.intersection(river.buffer(30)))
    for w in d['ways']:
        t = w[1]; k = t.get('highway')
        if k and k not in ('proposed', 'construction', 'corridor', 'steps') and t.get('bridge', 'no') != 'no' and len(w[2]) > 1:
            l = LineString(PL(w[2]))
            if l.intersects(river): bridges.append(l.buffer((way_width(t)[0] / 2 + (1.4 if k == 'motorway' else 2.6)) if k in ROADW else 2.4, cap_style=2).intersection(river.buffer(12)))
            elif l.intersects(pond): bridges.append(l.buffer(2.2, cap_style=2))
    bridge = unary_union(bridges).buffer(.6, join_style=2).buffer(-.6, join_style=2)
    rail = []
    for w in d['ways']:
        t = w[1]
        if t.get('railway') in ('rail', 'light_rail') and not tunnel(t) and (t.get('bridge', 'no') != 'no' or (num(t.get('layer'), 0) or 0) >= 1) and len(w[2]) > 1: rail.append(LineString(PL(w[2])).buffer(2.5, cap_style=2))
    rail = unary_union(rail).buffer(1).buffer(-1); rp = shapely.prepared.prep(rail)
    allb = unary_union([q for q in (Polygon(f[0]) for f, r in zip(foot, recs) if r[1] < 3) if rp.intersects(q)])
    rail = rail.difference(allb).simplify(.3); log('rail viaduct m2 %.0f' % rail.area)
    # ---- roads
    roads, graph_w = [], []
    for w in drive:
        l = LineString(PL(w[2]))
        if l.length < .5: continue
        ww, one = way_width(w[1]); roads.append(l.buffer(ww / 2, cap_style=1, quad_segs=4)); graph_w.append((w, ww, one))
    for w in d['ways']:
        t = w[1]
        if t.get('highway') == 'cycleway' and not tunnel(t) and len(w[2]) > 1 and t.get('segregated') != 'no': roads.append(LineString(PL(w[2])).buffer(1.35, cap_style=1, quad_segs=2))
    grass, hard, paths = [], [], []
    for a in d['areas']:
        t = a[2]
        if t.get('leisure') in ('park', 'garden', 'pitch', 'playground') or t.get('landuse') in ('grass', 'recreation_ground', 'flowerbed', 'village_green') or t.get('natural') in ('wood', 'scrub', 'grassland'):
            g = area_poly(a)
            if g.is_empty or not g.intersects(AREA) or t.get('garden:type') == 'roof_garden' or (num(t.get('layer'), 0) or 0) > 0 or (num(t.get('level'), 0) or 0) > 0: continue
            if t.get('surface') in ('paved', 'asphalt', 'concrete', 'paving_stones') or t.get('leisure') == 'playground': hard.append(g)
            else: grass.append(g)
        elif t.get('highway') == 'pedestrian' or t.get('area:highway') or t.get('place') == 'square':
            g = area_poly(a)
            if not g.is_empty: hard.append(g)
    for w in d['ways']:
        if w[1].get('highway') in ('footway', 'path', 'pedestrian', 'cycleway', 'steps', 'bridleway') and not tunnel(w[1]) and len(w[2]) > 1:
            paths.append(LineString(PL(w[2])).buffer({'pedestrian': 3, 'cycleway': 1.6, 'path': .8}.get(w[1]['highway'], 1.35), cap_style=1, quad_segs=2))
    yards = []
    if PART in ('bandra', 'bazaar', 'malabar'):   # the space between the houses is gardens and compounds, not paving; the promenade by the sea stays paved
        house = unary_union([Polygon(f[0]).buffer(2.2, join_style=2) for f in foot]); street = unary_union(roads).buffer(3.4, join_style=2); walk = unary_union(paths).buffer(.3)
        free = AREA.difference(house).difference(street).difference(walk).difference(unary_union(hard)).difference(river.buffer(15)).difference(bridge.buffer(6)).difference(unary_union(grass)); free = free.buffer(-1.6, join_style=2).buffer(1.6, join_style=2).simplify(.3)
        free = free.difference(CFG['paved']) if 'paved' in CFG else free; yards = [p for p in polys(free) if p.area > 45]; grass += yards; log('yards', len(yards), round(sum(p.area for p in yards)))
    log('roads', len(roads), 'grass', len(grass))
    # ---- graph: split ways at shared nodes
    use = Counter()
    for w, _, _ in graph_w:
        for i in w[3]: use[i] += 1
        use[w[3][0]] += 1; use[w[3][-1]] += 1
    gid, gxy, edges, epts = {}, [], [], []
    def gn(i, p):
        if i not in gid: gid[i] = len(gxy); gxy.append(p)
        return gid[i]
    hoods = [(P(n[1], n[2]), n[3]['name']) for n in d['nodes'] if n[3].get('place') in ('suburb', 'neighbourhood', 'quarter') and 'name' in n[3]]
    for w, ww, one in graph_w:
        pts, ids, s = PL(w[2]), w[3], 0; t = w[1]
        if t.get('oneway') == '-1': pts, ids = pts[::-1], ids[::-1]
        for j in range(1, len(ids)):
            if use[ids[j]] > 1 or j == len(ids) - 1:
                seg = pts[s:j + 1]
                if LineString(seg).length > .3 and any(AREA.contains(Point(p)) for p in seg):
                    edges.append((gn(ids[s], pts[s]), gn(ids[j], pts[j]), nm(t.get('name')), RANK.get(t['highway'].replace('_link', ''), 5), int(one), int(ww * 10), int(t.get('busway') is not None or t.get('lanes:psv') is not None or 'bus:lanes' in t), int(num(t.get('maxspeed'), 20))))
                    epts.append(np.asarray(seg, np.float32))
                s = j
    if PART in ('bandra', 'bazaar', 'malabar'):   # a one-way street that only leads off the edge of the ride is opened both ways, so that nobody is trapped
        hub = next(e[1] for e in edges if e[2] and (e[3] == 2 and names[e[2] - 1] == 'Hill Road' or PART in ('bazaar', 'malabar') and names[e[2] - 1] == CFG.get('hub', 'Mohammed Ali Road')))
        for turn in range(12):
            back, out = defaultdict(list), defaultdict(list)
            for e in edges:
                back[e[1]].append(e[0]); out[e[0]].append(e[1])
                if not e[4]: back[e[0]].append(e[1]); out[e[1]].append(e[0])
            def reach(g):
                S, L = {hub}, [hub]
                while L:
                    for m in g[L.pop()]:
                        if m not in S: S.add(m); L.append(m)
                return S
            A, B = reach(back), reach(out); n = 0
            for i, e in enumerate(edges):
                if e[4] and e[3] and ((e[1] not in A) or (e[0] not in B)): edges[i] = e[:4] + (0,) + e[5:]; n += 1
            if not n: break
            log('opened both ways', n)
    walkw = [w for w in d['ways'] if w[1].get('highway') in ('pedestrian', 'cycleway', 'footway', 'path') and w[1].get('name') and not tunnel(w[1]) and len(w[2]) > 1]
    log('graph nodes', len(gxy), 'edges', len(edges), 'named paths', len(walkw))
    deg = Counter()
    for e in edges: deg[e[0]] += 1; deg[e[1]] += 1
    # ---- crossings, signals and centre lines
    dtree = STRtree([LineString(p) for p in epts]); dl = [LineString(p) for p in epts]
    def road_at(x, z, r=6, maxrank=7):
        q = Point(x, z); best, bd = None, r
        for i in dtree.query(q.buffer(r)):
            if edges[i][3] > maxrank: continue
            dd = dl[i].distance(q)
            if dd < bd: best, bd = i, dd
        if best is None: return None
        l = dl[best]; s = l.project(q); a, b = l.interpolate(max(0, s - 1.5)), l.interpolate(min(l.length, s + 1.5)); c = l.interpolate(s)
        return best, math.atan2(b.y - a.y, b.x - a.x), c.x, c.y, bd, s
    cross, nomark = [], []
    for n in d['nodes']:
        t = n[3]
        if t.get('highway') != 'crossing' or t.get('crossing') in ('unmarked', 'no'): continue
        x, z = P(n[1], n[2]); r = road_at(x, z, 1.5, 6)
        if not r: continue
        kind = 1 if t.get('crossing') in ('zebra', 'marked', 'uncontrolled') or t.get('crossing:markings', '').startswith('zebra') or t.get('crossing_ref') == 'zebra' else 2 if 'signals' in t.get('crossing', '') or t.get('crossing') in ('toucan', 'pelican', 'puffin') else 0
        if not kind: continue
        cross.append((x, z, r[1], edges[r[0]][5] / 10, kind)); nomark.append(Point(x, z).buffer(edges[r[0]][5] / 20 + 3))
    for i, p in enumerate(gxy):
        if deg[i] >= 3: nomark.append(Point(p).buffer(7.5))
    centre, ckind = [], []
    for e, p in zip(edges, epts):
        if e[4] or e[3] > 5 or e[5] < 62: continue
        l = LineString(p); a = 7.5 if deg[e[0]] >= 3 else 0; b = 7.5 if deg[e[1]] >= 3 else 0
        if l.length - a - b < 5: continue
        l = shapely.ops.substring(l, a, l.length - b); centre.append(np.asarray(l.coords, np.float32)); ckind.append(1 if e[3] < 3 else 0)
    stops = []
    for i, e in enumerate(edges):
        for end in (0, 1):
            if deg[e[end]] >= 3 and e[3] <= 5 and (end == 1 or not e[4]) and dl[i].length > 16:
                l = dl[i]; s = l.length - 6.4 if end else 6.4; a = l.interpolate(s); b = l.interpolate(s + (.5 if end else -.5)); stops.append((a.x, a.y, math.atan2(b.y - a.y, b.x - a.x), e[5] / 10, e[4]))
    # ---- points: furniture, trees, docks
    KIND = {k: i for i, k in enumerate(['tree', 'lamp', 'phone', 'post', 'bollard', 'busstop', 'bench', 'tube', 'signal', 'dock', 'bin', 'belisha', 'cabinet'])}
    pts = []
    def add(k, x, z, yaw=None, s=None, v=0):
        if not AREA.contains(Point(x, z)): return
        if yaw is None:
            r = road_at(x, z, 25, 7); yaw = math.atan2(r[3] - z, r[2] - x) if r else rnd(x) * 6.28
        pts.append((KIND[k], x, z, yaw, nm(s), v))
    treepts = []
    for n in d['nodes']:
        t = n[3]; x, z = P(n[1], n[2]); a, hw = t.get('amenity'), t.get('highway')
        if t.get('natural') == 'tree':
            treepts.append((x, z)); h = num(t.get('height')); add('tree', x, z, rnd(n[0]) * 6.28, None, int(h * 10) if h and 3 < h < 40 else 0)
        elif a == 'telephone' or t.get('man_made') == 'telephone_box': add('phone', x, z)
        elif a == 'post_box': add('post', x, z)
        elif t.get('barrier') == 'bollard': add('bollard', x, z)
        elif hw == 'bus_stop': add('busstop', x, z, None, t.get('name'))
        elif a == 'bench': add('bench', x, z)
        elif t.get('railway') == 'subway_entrance': add('tube', x, z, None, t.get('name'))
        elif a == 'waste_basket': add('bin', x, z)
        elif t.get('man_made') == 'street_cabinet': add('cabinet', x, z)
    ttree = STRtree([Point(p) for p in treepts])
    k = 0
    for a in d['areas']:
        if (a[2].get('natural') == 'wood' or a[2].get('leisure') == 'park') and 'Maidan' not in a[2].get('name', ''):
            g = area_poly(a).intersection(AREA)
            if g.is_empty or g.area < 700: continue
            x0, z0, x1, z1 = g.bounds; step = 9 if a[2].get('natural') == 'wood' else 24
            for x in np.arange(x0, x1, step):
                for z in np.arange(z0, z1, step):
                    k += 1; q = Point(x + rnd(k, 1) * step * .8, z + rnd(k, 2) * step * .8)
                    if g.contains(q) and not len(ttree.query(q.buffer(9))): add('tree', q.x, q.y, rnd(k) * 6.28)
    for p in yards:
        x0, z0, x1, z1 = p.bounds; q0 = shapely.prepared.prep(p.buffer(-.8))
        for x in np.arange(x0, x1, 10):
            for z in np.arange(z0, z1, 10):
                k += 1; q = Point(x + rnd(k, 1) * 9, z + rnd(k, 2) * 9)
                if rnd(k, 3) < (.12 if PART == 'malabar' else .33) and q0.contains(q): add('tree', q.x, q.y, rnd(k) * 6.28)
    lamps = 0
    for i, e in enumerate(edges):
        if e[3] > 6: continue
        l = dl[i]; side = 1 if i % 2 else -1; s = 9.0
        while s < l.length - 5:
            a = l.interpolate(s); b = l.interpolate(s + .5); dx, dz = (b.x - a.x) * 2, (b.y - a.y) * 2; off = (e[5] / 20 + .75) * side
            x, z = a.x - dz * off, a.y + dx * off
            add('lamp', x, z, math.atan2(-dx * off, dz * off)); side = -side; s += 24; lamps += 1
    # street trees: Mumbai's streets are full of them and the map has hardly any
    LEAFY = CFG['leafy']; deck = shapely.prepared.prep(bridge.buffer(4))
    for i, e in enumerate(edges):
        if e[3] > 6: continue
        if e[3] < 1 and PART == 'bandra' or deck.intersects(dl[i]): continue
        if PART == 'bazaar' and dl[i].distance(Point(78, 742)) < 62: continue   # nothing in front of the station
        l = dl[i]; nmx = names[e[2] - 1] if e[2] else ''; leafy = any(q in nmx for q in LEAFY); s = 6 + rnd(i, 40) * 8
        for side in (-1, 1):
            s = 6 + rnd(i, 41 + side) * 9
            while s < l.length - 6:
                k += 1
                if rnd(k, 43) < (.8 if leafy else CFG.get('bare', .36)):
                    a = l.interpolate(s); b = l.interpolate(s + .5); dx, dz = (b.x - a.x) * 2, (b.y - a.y) * 2; off = (e[5] / 20 + .95) * side; x, z = a.x - dz * off, a.y + dx * off
                    if not len(ttree.query(Point(x, z).buffer(6))): add('tree', x, z, rnd(k) * 6.28)
                s += (11 if leafy else 15) + rnd(k, 44) * 7
    if PART in ('bazaar', 'malabar'):   # the old campus and the hospital grounds stand under big trees
        for p in yards:
            x0, z0, x1, z1 = p.bounds
            for i in range(int((x1 - x0) // 15) + 1):
                for j in range(int((z1 - z0) // 15) + 1):
                    k += 1; x, z = x0 + (i + rnd(k, 61)) * 15, z0 + (j + rnd(k, 62)) * 15
                    if rnd(k, 63) < (.62 if PART == 'bazaar' else .3) and p.buffer(-3).contains(Point(x, z)) and not ('open' in CFG and CFG['open'].contains(Point(x, z))): add('tree', x, z, rnd(k) * 6.28)
    for x, z, y, w, kd in cross:
        if kd == 1:
            for sd in (-1, 1): 0 and add('belisha', x - math.sin(y) * (w / 2 + .7) * sd + math.cos(y) * 1.9, z + math.cos(y) * (w / 2 + .7) * sd + math.sin(y) * 1.9, y)
        else:
            for sd in (-1, 1): add('signal', x - math.sin(y) * (w / 2 + .6) * sd + math.cos(y) * 2.2 * -sd, z + math.cos(y) * (w / 2 + .6) * sd - math.sin(y) * 2.2 * sd, y + (math.pi if sd > 0 else 0))
    for b in []:
        x, z = P(b['lon'], b['lat'])
        if not AREA.contains(Point(x, z)): continue
        q = {p['key']: p['value'] for p in b['additionalProperties']}
        if q.get('Installed') == 'false': continue
        r = road_at(x, z, 40, 7); add('dock', x, z, (r[1] if r else 0), re.sub(r'\s+,', ',', b['commonName']).strip(), int(q.get('NbDocks') or 20))
    if 'open' in CFG: pts = [p for p in pts if p[0] != KIND['tree'] or not CFG['open'].contains(Point(p[1], p[2]))]
    log('points', Counter(p[0] for p in pts))
    # ---- tiles
    def T(gs):
        gs = [p for g in gs for p in polys(g)]; return (STRtree(gs), gs)
    big = lambda g, n=8: [p for x in np.arange(X0 - 300, X1 + 300, 512) for z in np.arange(Z0 - 300, Z1 + 300, 512) for p in polys(g.intersection(box(x, z, x + 512.01, z + 512.01)))]
    water = river.union(pond)
    bypt = defaultdict(list)
    for i, p in enumerate(pts): bypt[(math.floor(p[1] / TILE), math.floor(p[2] / TILE))].append((i, (p[1], p[2])))
    # streets that run under a building keep their carriageway: the game opens an archway there
    ctree = STRtree(collide); under = 0
    for e, l in zip(edges, dl):
        for i in ctree.query(l):
            for q in lines(l.intersection(collide[i])):
                if q.length > .3 and e[3] <= 7: under += 1; passages.append(l.intersection(q.buffer(2.6)).buffer(e[5] / 20, cap_style=2, join_style=2))
    log('streets under buildings', under)
    share = dict(bld=T(collide), water=T(big(water)), bridge=T(polys(bridge)), roads=T(roads), passages=T(passages), grass=T(grass), hard=T(hard), paths=T(paths), nomark=T(nomark), pts=dict(bypt))
    jobs = [(tx, tz) for tx in range(math.floor(X0 / TILE), math.ceil(X1 / TILE)) for tz in range(math.floor(Z0 / TILE), math.ceil(Z1 / TILE)) if AREA.intersects(box(tx * TILE, tz * TILE, (tx + 1) * TILE, (tz + 1) * TILE))]
    log('tiles', len(jobs))
    if os.environ.get('CACHE'): pickle.dump((share, jobs), open(os.environ['CACHE'], 'wb'))
    with Pool(4, init, (share,)) as pool: res = pool.map(safe_tile, jobs, chunksize=2)
    bad = [r for r in res if len(r) == 2]
    if bad:
        log(len(bad), 'tiles failed'); [print(j, t[-700:]) for j, t in bad[:4]]; sys.exit(1)
    log('tiles done')
    g = Pack(); idx = []; vo = io = 0; V, I = [], []; kerbs, yellows = [], []; keep = {}
    for job, out, kb, yl, pp in sorted(res, key=lambda r: r[0]):
        row = [*job]
        for k in ('road', 'pave', 'grass', 'gravel'):
            v, i = out[k]; row += [vo, len(v), io, len(i)]; V.append(v); I.append(i); vo += len(v); io += len(i)
        ks = len(kerbs); ys = len(yellows); kerbs += kb; yellows += yl; idx.append(row + [ks, len(kb), ys, len(yl)])
        for i, x, z in pp: keep[i] = (x, z)
    g.add('v', np.concatenate(V).ravel()); g.add('i', np.concatenate(I)); g.polylines('kerb', kerbs); g.polylines('yellow', yellows)
    g.polylines('centre', centre); g.add('ckind', np.array(ckind, np.uint8)); g.add('cross', np.array(cross, np.float32).ravel()); g.add('stops', np.array(stops, np.float32).ravel())
    def mesh(gm):
        v, t = [], []; n = 0
        for p in polys(gm):
            r = [np.asarray(p.exterior.coords)[:-1]] + [np.asarray(q.coords)[:-1] for q in p.interiors]; vv = np.concatenate(r)
            ii = np.asarray(earcut.triangulate_float64(vv, np.cumsum([len(q) for q in r]).astype(np.uint32)), np.uint32).reshape(-1, 3)
            a, b, c = vv[ii[:, 0]], vv[ii[:, 1]], vv[ii[:, 2]]; cr = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); ii[cr > 0] = ii[cr > 0][:, ::-1]
            v.append(vv); t.append(ii.ravel() + n); n += len(vv)
        return (np.concatenate(v).astype(np.float32).ravel(), np.concatenate(t).astype(np.uint32)) if v else (np.zeros(0, np.float32), np.zeros(0, np.uint32))
    if CFG.get('sea'): a, b, y = sea(d, river, bridge); g.add('river.v', a); g.add('river.i', b); g.add('river.y', y)
    for k, gm in dict(**({} if CFG.get('sea') else dict(river=river.simplify(.3))), pond=pond.simplify(.2), bridge=bridge.simplify(.15), rail=rail).items():
        a, b = mesh(gm); g.add(k + '.v', a); g.add(k + '.i', b)
    inb = AREA.buffer(-1)
    bank = [np.asarray(l.simplify(.15).coords, np.float32) for l in lines((river.boundary or Polygon()).intersection(inb).difference(bridge.buffer(.05))) if l.length > 1]
    para = [np.asarray(l.simplify(.15).coords, np.float32) for l in lines((bridge.boundary or Polygon()).intersection(water.buffer(-.05))) if l.length > 1]
    pb = [np.asarray(l.simplify(.2).coords, np.float32) for l in lines((pond.boundary or Polygon()).intersection(inb).difference(bridge.buffer(.05))) if l.length > 1]
    rl = [np.asarray(l.coords, np.float32) for p in polys(rail) for l in [p.exterior, *p.interiors]]
    g.polylines('bank', bank); g.polylines('parapet', para); g.polylines('pondedge', pb); g.polylines('railedge', rl)
    g.save(outdir + '/ground.json', dict(tile=TILE, tiles=idx, bounds=[X0, Z0, X1, Z1], area=[[round(a, 2), round(b, 2)] for a, b in AREA.exterior.coords[:-1]]))
    # ---- buildings
    b = Pack(); R = recs
    rings = [r for f in foot for r in f]; b.polylines('ring', rings); b.add('rings', np.cumsum([0] + [len(f) for f in foot]).astype(np.uint32))
    for k, i, dt in (('h', 0, 'float32'), ('mh', 1, 'float32'), ('rh', 2, 'float32'), ('rdir', 3, 'float32'), ('mat', 4, 'uint8'), ('col', 5, 'int32'), ('rcol', 6, 'int32'), ('roof', 7, 'uint8'), ('use', 8, 'uint8'), ('name', 9, 'uint32'), ('seed', 10, 'uint16'), ('lm', 11, 'uint8')):
        b.add(k, np.array([r[i] for r in R]).astype(dt))
    b.save(outdir + '/buildings.json')
    F = 'src/mumbai/landmarks/ids.json'; ids = json.load(open(F)); ids.update({str(i): made[i] for i in CFG['ids']}); json.dump(ids, open(F, 'w'))
    # ---- streets and points
    s = Pack(); s.add('nodes', np.array(gxy, np.float32).ravel()); s.add('edges', np.array(edges, np.int32).ravel()); s.polylines('edge', epts)
    s.polylines('walk', [np.asarray(PL(w[2]), np.float32) for w in walkw]); s.add('walkname', np.array([nm(w[1]['name']) for w in walkw], np.uint32))
    q = [(p[0], *keep[i], *p[3:]) for i, p in enumerate(pts) if i in keep]
    s.add('pts', np.array([(a, x, z, y, n, v) for a, x, z, y, n, v in q], np.float32).ravel()); log('kept points', Counter(p[0] for p in q))
    sig = [(x, z, r[1], r[0]) for n in d['nodes'] if n[3].get('highway') == 'traffic_signals' for x, z in [P(n[1], n[2])] for r in [road_at(x, z, 1.5, 6)] if r]
    s.add('signals', np.array(sig, np.float32).ravel())
    if CFG.get('sea'): horizon(d, ov, outdir)
    if PART == 'malabar': heights(d, river, foot, graph_w, outdir)
    s.save(outdir + '/streets.json', dict(names=names, hoods=[[round(p[0]), round(p[1]), n] for p, n in hoods], kinds=list(KIND)))

# ---------------------------------------------------------------- Bandra: what its map needs that Colaba's did not
def bandra(d):
    """The village lanes, open streets where the map says private, and two gaps between the carriageways of the bridge to turn round in."""
    CFG['village'] = unary_union([Polygon([P(b, a) for a, b in q]) for q in (((19.0545, 72.8226), (19.0552, 72.8252), (19.0580, 72.8250), (19.0586, 72.8228), (19.0560, 72.8230)), ((19.0510, 72.8270), (19.0540, 72.8262), (19.0548, 72.8310), (19.0528, 72.8312), (19.0512, 72.8290)))])
    d['ways'] = [list(w) for w in d['ways']]; nid = -1; two = []
    for w in d['ways']:
        t = w[1]; n = t.get('name', '')
        if n in ('B J Road', 'Byramji Jeejeebhoy Road'): t.update(highway='tertiary', oneway='no', lanes='2', name='Bandstand, B J Road')
        if n == 'Rajiv Gandhi Sea Link' or (t.get('highway') == 'motorway' and w[2][0][1] < 19.05): t['name'] = LINK
        if n == 'K C Road': t['name'] = 'K C Marg'
        if n in ('Kane Road', 'Mount Mary Road'): t['oneway'] = 'no'
    for lat in (19.0296, 19.0186):
        ends = []
        for w in d['ways']:
            if w[1].get('highway') != 'motorway' or w[1].get('name') != LINK: continue
            for j, (a, b) in enumerate(zip(w[2], w[2][1:])):
                if (a[1] - lat) * (b[1] - lat) < 0 and a[0] < 72.819:
                    k = (lat - a[1]) / (b[1] - a[1]); q = (a[0] + (b[0] - a[0]) * k, lat); w[2].insert(j + 1, q); w[3] = [*w[3]]; w[3].insert(j + 1, nid); ends.append((nid, q)); nid -= 1; break
        log('turning place', lat, ends); assert len(ends) == 2
        two.append([nid, dict(highway='tertiary', oneway='no', bridge='yes', layer='1', lanes='3', name=LINK), [e[1] for e in ends], [e[0] for e in ends]]); nid -= 1
    d['ways'] += two
    for a in d['areas']:
        if a[0] == 635294991: a[2]['height'] = '74'   # the tall hotel at Land's End
    d['ways'] = [w for w in d['ways'] if 'railway' not in w[1]]   # the new metro is nowhere near the ride
def bazaar(d):
    """The flyover leaves the streets (the game builds it overhead), the lanes get their real width, and the gaps the map leaves between houses are filled with shop-houses."""
    old = CFG['old'] = Polygon([P(b, a) for a, b in ((18.9428, 72.8284), (18.9466, 72.83305), (18.9478, 72.8344), (18.9484, 72.8354), (18.9489, 72.8386), (18.9575, 72.8386), (18.9575, 72.8284))])
    d['ways'] = [list(w) for w in d['ways']]; fly = []; ways = []
    for w in d['ways']:
        t = w[1]; n = t.get('name', '')
        if n.replace(' ', '').startswith('J.J.Flyover'): fly.append(PL(w[2])); continue
        if n == 'Muhammad Ali Road': t['name'] = 'Mohammed Ali Road'
        if n == 'Dr Dadabhai Naoroji Road': t['name'] = 'Dadabhai Naoroji Road'
        if n == 'Corporation Street': t['name'] = 'Mahapalika Marg'
        if t.get('highway') in ('residential', 'living_street', 'service', 'unclassified') and old.intersects(LineString(PL(w[2]))) and len(w[2]) > 1: t['width'] = {'residential': '4.6', 'unclassified': '5', 'living_street': '3.8', 'service': '3.4'}[t['highway']]; t.pop('lanes', None)
        ways.append(w)
    d['ways'] = ways; 
    st = [LineString(PL(w[2])).buffer(way_width(w[1])[0] / 2 + (1.0 if w[1].get('width') else 2.5), cap_style=1, quad_segs=2) for w in ways if w[1].get('highway') in ROADW and not tunnel(w[1]) and len(w[2]) > 1]
    st += [LineString(PL(w[2])).buffer(1.6, quad_segs=2) for w in ways if w[1].get('highway') in ('footway', 'pedestrian', 'path', 'steps') and not tunnel(w[1]) and len(w[2]) > 1]
    road = unary_union([LineString(PL(w[2])).buffer(way_width(w[1])[0] / 2 + .95, quad_segs=3) for w in ways if w[1].get('highway') in ROADW and not tunnel(w[1]) and len(w[2]) > 1]); two = sorted([LineString(l) for l in fly], key=lambda l: -l.length)[:2]; A, B = two if two[0].coords[0][1] > two[0].coords[-1][1] else two[::-1]; piers = []; at = 150.; miss = 0   # pillars of the flyover: in the middle, clear of the carriageways under it
    while at < A.length - 5 and A.interpolate(at).y > -1100:
        best = None
        for q in sorted(np.arange(-9, 9.1, 1.5), key=abs):
            p = A.interpolate(at + q); b = B.interpolate(B.project(p)); both = p.distance(b) < 14; m = Point((p.x + b.x) / 2, (p.y + b.y) / 2) if both else p
            for off in (0, 1.2, -1.2, 2.4, -2.4, 3.6, -3.6):
                e = A.interpolate(at + q + 1); dl = math.hypot(e.x - p.x, e.y - p.y) or 1; c = Point(m.x - (e.y - p.y) / dl * off, m.y + (e.x - p.x) / dl * off); r = road.distance(c)
                if r > 0 and (best is None or abs(off) < abs(best[3])): best = (c.x, c.y, both, off, math.atan2(e.x - p.x, e.y - p.y))
            if best and abs(best[3]) < 1.3: break
        if best: piers.append([round(best[0], 1), round(best[1], 1), int(best[2]), round(best[4], 3), round(-best[3], 1)])
        else: miss += 1
        at += 27
    log('pillars', len(piers), 'no room for', miss); json.dump(dict(lines=[[[round(x, 1), round(z, 1)] for x, z in l] for l in fly], piers=piers), open('src/mumbai/bazaar/flyover.json', 'w'))
    rails = unary_union([LineString(PL(w[2])).buffer(9) for w in ways if w[1].get('railway') == 'rail' and len(w[2]) > 1])
    CFG['paved'] = old.union(rails.buffer(14)).union(Point(78, 742).buffer(75)).union(box(70, 600, 240, 830))
    for a in d['areas']:   # what stands over the tracks is a platform roof
        if a[2].get('building', 'no') == 'no' or a[0] in (107441517, 18045768, 647133455): continue
        g = area_poly(a)
        if not g.is_empty and g.area > 1 and g.intersection(rails).area > .3 * g.area: a[2].update({'building': 'roof', 'height': '5.4', 'min_height': '4.7'})
    R = [list(q.simplify(.4).coords) for w in ways if w[1].get('railway') == 'rail' and len(w[2]) > 1 for q in lines(LineString(PL(w[2])).intersection(AREA.buffer(40)))]
    json.dump([[[round(x, 1), round(z, 1)] for x, z in l] for l in R], open('src/mumbai/bazaar/rails.json', 'w')); log('tracks', len(R))
    kept = [area_poly(a) for a in d['areas'] if a[2].get('building', 'no') != 'no']; openland = [area_poly(a) for a in d['areas'] if a[2].get('leisure') in ('park', 'garden', 'pitch', 'playground') or a[2].get('landuse') == 'cemetery' or a[2].get('natural') == 'water']
    street = unary_union(st); zone = old.intersection(AREA.buffer(36)); blocks = [b for b in polys(zone.difference(street).difference(rails).difference(unary_union([o for o in openland if not o.is_empty]))) if b.area > 40]; n = 0; oid = 9 * 10 ** 11
    for bi, b in enumerate(blocks):
        near = [k for k in kept if k.intersects(b)]; taken = unary_union(near).buffer(.12, join_style=2) if near else Polygon(); b = b.simplify(.25).buffer(-.02)
        for q in polys(b):
            r = shapely.geometry.polygon.orient(q, 1).exterior; L = r.length; s = rnd(oid, 1) * 3
            while s < L - 2.5:
                oid += 1; w = min(6.4 + 6.2 * rnd(oid, 2), L - s); dp = 11 + 6 * rnd(oid, 3); p0, p1 = r.interpolate(s), r.interpolate(s + w); s += w; dx, dz = p1.x - p0.x, p1.y - p0.y; m = math.hypot(dx, dz)
                if m < 2.6: continue
                nx, nz = -dz / m, dx / m; g = Polygon([(p0.x, p0.y), (p1.x, p1.y), (p1.x + nx * dp, p1.y + nz * dp), (p0.x + nx * dp, p0.y + nz * dp)]).intersection(q)
                if g.is_empty: continue
                g = max(polys(g.difference(taken).buffer(-.35, join_style=2).buffer(.35, join_style=2)) or [Polygon()], key=lambda p: p.area)
                if g.is_empty or g.area < 16: continue
                mr = g.minimum_rotated_rectangle
                if g.area / mr.area < .52 or min(LineString(list(mr.exterior.coords)[:2]).length, LineString(list(mr.exterior.coords)[1:3]).length) < 2.8: continue
                g = Polygon(g.exterior).simplify(.15); taken = taken.union(g.buffer(.03, join_style=2)); n += 1
                shop = {'building': 'retail'} if rnd(oid, 4) < .8 else {'building': 'yes'}
                d['areas'].append((oid, True, shop, [([(LON0 + x / KX, LAT0 - z / KZ) for x, z in g.exterior.coords], [])]))
    log('blocks', len(blocks), 'houses put into the gaps', n)
def malabar(d):
    """Private gates that everybody walks through stay open; the beach is no garden."""
    CFG['paved'] = unary_union([area_poly(a) for a in d['areas'] if a[2].get('natural') in ('beach', 'sand', 'bare_rock')]).buffer(2).union(Polygon([(-1075, 700), (-990, 700), (-990, 860), (-1075, 860)])); CFG['level'] = [Point(196, -318).buffer(9), Polygon([(-1057, 720), (-1007, 728), (-1019, 788), (-1018, 840), (-1041, 841), (-1059, 772)]).buffer(17)]; CFG['open'] = CFG['paved'].union(Polygon([(165, -345), (225, -365), (520, -130), (400, 30), (240, 20), (110, -190)])).union(box(-1110, 690, -980, 870))
    d['ways'] = [list(w) for w in d['ways']]
    for w in d['ways']:
        t = w[1]
        if t.get('highway') in ('residential', 'service', 'living_street', 'tertiary') and len(w[2]) > 1 and 'width' not in t: t['width'] = {'residential': '6', 'service': '4', 'living_street': '4', 'tertiary': '8'}[t['highway']]; t.pop('lanes', None)
def heights(d, river, foot, graph_w, outdir):
    """public/data/<part>/lift.json: height of the ground every 2.5 m, from the open elevation tiles in work/<part>/ (t_x_y.png, zoom 14), smoothed; every house gets a level place to stand on."""
    from PIL import Image, ImageDraw
    from scipy.ndimage import gaussian_filter, minimum_filter, map_coordinates, distance_transform_edt, label
    D = os.environ['DEM']; F = sorted(re.match(r't_(\d+)_(\d+)', f).groups() for f in os.listdir(D) if f.startswith('t_')); xs = sorted({int(a) for a, _ in F}); ys = sorted({int(b) for _, b in F})
    M = np.vstack([np.hstack([np.asarray(Image.open(f'{D}/t_{x}_{y}.png').convert('RGB')).astype(float) for x in xs]) for y in ys]); H = np.clip(M[..., 0] * 256 + M[..., 1] + M[..., 2] / 256 - 32768, 0, 200)
    H = gaussian_filter(minimum_filter(H, 5), 4.2)   # roofs and trees come off, and the steps of the survey
    s = 2.5; pad = 500; x0, z0 = X0 - pad, Z0 - pad; w, h = int((X1 - X0 + 2 * pad) / s), int((Z1 - Z0 + 2 * pad) / s); cx, cz = np.meshgrid(x0 + (np.arange(w) + .5) * s, z0 + (np.arange(h) + .5) * s)
    lat, lon = LAT0 - cz / KZ, LON0 + cx / KX; n = 2 ** 14 * 256; T = map_coordinates(H, [(1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * n - ys[0] * 256, (lon + 180) / 360 * n - xs[0] * 256], order=1, mode='nearest')
    def draw(gs, val=1):
        im = Image.new('L', (w, h)); dr = ImageDraw.Draw(im)
        for g in gs:
            for p in polys(g):
                dr.polygon([((x - x0) / s, (z - z0) / s) for x, z in p.exterior.coords], fill=val)
                for q in p.interiors: dr.polygon([((x - x0) / s, (z - z0) / s) for x, z in q.coords], fill=0)
        return np.asarray(im) > 0
    wet = draw([river]); T = gaussian_filter(T, 5); shore = distance_transform_edt(~wet) * s; T *= np.clip((shore - 4) / 46, 0, 1) ** .8; T = gaussian_filter(T, 2.2); T[wet] = 0
    road = draw([LineString(PL(q[2])).buffer(ww / 2 + 2.2) for q, ww, _ in graph_w if len(q[2]) > 1]); out = T.copy(); houses = [Polygon(f[0]).buffer(3.2, join_style=2) for f in foot] + CFG.get('level', []); tight = draw([Polygon(f[0]).buffer(1.4, join_style=2) for f in foot]); whole = (draw(houses) & ~road | tight) & ~wet; lab, k = label(whole); flat = 0
    from scipy.ndimage import minimum, maximum
    ix = np.arange(1, k + 1); lo, hi = minimum(T, lab, ix), maximum(T, lab, ix); L = np.concatenate([[0], np.where(hi - lo < 4.5, lo + (hi - lo) * .15, np.nan)])[lab]; ok = whole & ~np.isnan(L); out[ok] = L[ok]; rest = whole & np.isnan(L)
    for g in houses:   # long rows on a slope: each house by itself
        a, b, c, e = g.bounds; i0, i1, j0, j1 = max(0, int((b - z0) / s)), int((e - z0) / s) + 1, max(0, int((a - x0) / s)), int((c - x0) / s) + 1; box_ = rest[i0:i1, j0:j1]
        if not box_.any(): continue
        im = Image.new('L', (j1 - j0, i1 - i0)); ImageDraw.Draw(im).polygon([((x - x0) / s - j0, (z - z0) / s - i0) for x, z in g.exterior.coords], fill=1); m = (np.asarray(im) > 0)[:box_.shape[0], :box_.shape[1]] & box_
        if m.any(): t = T[i0:i1, j0:j1][m]; out[i0:i1, j0:j1][m] = t.min() + (t.max() - t.min()) * .15; flat += 1
    sl = []
    for q, ww, _ in graph_w:
        l = LineString(PL(q[2]))
        for a in np.arange(0, l.length - 20, 20):
            p, r = l.interpolate(a), l.interpolate(a + 20); f = lambda c: T[min(h - 1, max(0, int((c.y - z0) / s))), min(w - 1, max(0, int((c.x - x0) / s)))]; sl.append(abs(f(r) - f(p)) / 20)
    log('ground', w, h, 'highest %.0f m' % out.max(), 'streets: median slope %.1f%%, 95%% under %.1f%%, steepest %.1f%%' % tuple(100 * v for v in (np.median(sl), np.quantile(sl, .95), max(sl))), 'pads', k, flat)
    I = np.round(out / .02).astype(np.int32); dl = np.diff(I, axis=1, prepend=0).astype(np.int16); json.dump(dict(w=w, h=h, x0=x0, z0=z0, s=s, k=.02, d=base64.b64encode(dl.astype('<i2').tobytes()).decode()), open(outdir + '/lift.json', 'w')); log('lift.json', os.path.getsize(outdir + '/lift.json') // 1024, 'KB')
def sea(d, river, bridge):
    """Open water to the horizon, on a grid; it lies just under the sea wall at the shore and sinks towards deep water, so that the bridge stands high over it."""
    q = lambda c: Polygon([P(b, a) for a, b in c]); W = -2.8
    full = unary_union([area_poly(a) for a in d['areas'] if a[2].get('name') == 'Arabian Sea'] + [q(((18.90, 72.70), (18.90, 72.8086), (19.15, 72.8086), (19.15, 72.70))), q(((19.0127, 72.8084), (19.0127, 72.8155), (18.99, 72.8115), (18.97, 72.8084))), q(((19.0613, 72.8084), (19.0613, 72.8222), (19.075, 72.8205), (19.11, 72.822), (19.15, 72.8084)))]).buffer(1).buffer(-1).simplify(.3)
    CFG['full'] = full; shore = full.boundary; near = AREA.buffer(500); x0, z0, x1, z1 = full.bounds; V, I, Y = [], [], []; n = 0; B = 384
    shapely.prepare(shore); shapely.prepare(full)
    for bx in range(math.floor(x0 / B), math.ceil(x1 / B)):
        for bz in range(math.floor(z0 / B), math.ceil(z1 / B)):
            c = box(bx * B, bz * B, (bx + 1) * B, (bz + 1) * B)
            if not full.intersects(c): continue
            fine = near.intersects(c) and shore.distance(c) < 420; m = 12 if fine else 1; s = B / m
            for i in range(m):
                for j in range(m):
                    for p in polys(full.intersection(box(bx * B + i * s, bz * B + j * s, bx * B + (i + 1) * s, bz * B + (j + 1) * s))):
                        r = [np.asarray(p.exterior.coords)[:-1]] + [np.asarray(h.coords)[:-1] for h in p.interiors]; v = np.concatenate(r); ii = np.asarray(earcut.triangulate_float64(v, np.cumsum([len(h) for h in r]).astype(np.uint32)), np.uint32).reshape(-1, 3)
                        a, b, e = v[ii[:, 0]], v[ii[:, 1]], v[ii[:, 2]]; cr = (b[:, 0] - a[:, 0]) * (e[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (e[:, 0] - a[:, 0]); ii[cr > 0] = ii[cr > 0][:, ::-1]
                        dist = shapely.distance(shapely.points(v), shore); k = np.clip(dist / 420, 0, 1); y = W - (CFG['sea'] + W) * k * k * (3 - 2 * k)
                        V.append(v); I.append(ii.ravel() + n); Y.append(y); n += len(v)
    log('sea points', n); return np.concatenate(V).astype(np.float32).ravel(), np.concatenate(I).astype(np.uint32), np.concatenate(Y).astype(np.float32)
def horizon(d, extra, outdir):
    """Everything past the edge of the ride: plain blocks for the towers of Worli and Dadar, the land they stand on, the far roads on stilts."""
    h = Pack(); R = []; seen = set(); done = AREA.buffer(CFG['around']); more = []
    for e in json.load(open(extra))['elements']:
        if e['type'] == 'way': more.append((e['id'], True, e['tags'], [([(p['lon'], p['lat']) for p in e['geometry']], [])]))
    for a in [*d['areas'], *more]:
        t = a[2]
        if t.get('building', 'no') in ('no', 'construction') or a[0] in seen: continue
        seen.add(a[0]); g = area_poly(a)
        if g.is_empty or g.area < 70 or done.contains(g.centroid) or CFG['full'].contains(g.centroid): continue
        m = g.minimum_rotated_rectangle
        if m.geom_type != 'Polygon': continue
        c = np.asarray(m.exterior.coords); u, v = c[1] - c[0], c[2] - c[1]; w, l = np.hypot(*u), np.hypot(*v); k = math.sqrt(min(1, g.area / max(1, w * l))); lat = LAT0 - g.centroid.y / KZ; r = rnd(a[0]); r2 = rnd(a[0], 2)
        H = num(t.get('height')) or (num(t.get('building:levels')) or 0) * 3.5
        if not H: H = 8 + r * 12 if g.area < 260 else ((14 + r2 * 18 if r < .6 else 40 + r2 * 60 if r < .84 else 110 + r2 * 130) if lat < 19.024 else (14 + r2 * 16 if r < .8 else 34 + r2 * 60 if r < .97 else 60 + r2 * 40))
        H = min(H, 7.5 * k * min(w, l) + 12)
        R.append((g.centroid.x * 4, g.centroid.y * 4, w * k * 20, l * k * 20, math.atan2(u[1], u[0]) * 5000, min(H, 320) * 20))
    h.add('blocks', np.round(np.array(R)).clip(-32767, 32767).astype(np.int16).ravel())
    land = box(*P(72.795, 19.16), *P(72.93, 18.93)).difference(CFG['full'].buffer(.5)).difference(AREA.buffer(96, join_style=2)).simplify(1.5)
    v, t, n = [], [], 0
    for p in polys(land):
        r = [np.asarray(p.exterior.coords)[:-1]] + [np.asarray(q.coords)[:-1] for q in p.interiors]; vv = np.concatenate(r); ii = np.asarray(earcut.triangulate_float64(vv, np.cumsum([len(q) for q in r]).astype(np.uint32)), np.uint32).reshape(-1, 3)
        a, b, c = vv[ii[:, 0]], vv[ii[:, 1]], vv[ii[:, 2]]; cr = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); ii[cr > 0] = ii[cr > 0][:, ::-1]; v.append(vv); t.append(ii.ravel() + n); n += len(vv)
    h.add('land.v', np.concatenate(v).astype(np.float32).ravel()); h.add('land.i', np.concatenate(t).astype(np.uint32)); h.polylines('shore', [np.asarray(l.coords, np.float32) for p in polys(land) for l in lines(p.boundary.intersection(CFG['full'].buffer(2))) if l.length > 4])
    dk = [q for w in d['ways'] if w[1].get('highway') in ('motorway', 'motorway_link') and w[1].get('bridge') and len(w[2]) > 1 for q in lines(LineString(PL(w[2])).difference(AREA.buffer(99, join_style=2))) if q.length > 5]
    h.polylines('deck', [np.asarray(q.coords, np.float32) for q in dk])
    # the box girder under the bridge and the piers it stands on; the two cable-stayed stretches have towers instead
    tower, small = (Point(P(72.816853, 19.0350)), 232), (Point(P(72.813511, 19.0222)), 118); gd, pr = [], []; shore = CFG['full'].boundary
    for w in d['ways']:
        if w[1].get('highway') not in ('motorway', 'motorway_link') or len(w[2]) < 2 or not (w[1].get('bridge') or w[1].get('name') == LINK): continue
        for q in lines(LineString(PL(w[2])).intersection(CFG['full'].buffer(8))):
            if q.length < 8: continue
            wide = way_width(w[1])[0]; gd.append(np.asarray([(wide, 0), *q.coords], np.float32)); s = 25
            while s < q.length:
                c = q.interpolate(s); e = q.interpolate(s + .5)
                if tower[0].distance(c) > tower[1] and small[0].distance(c) > small[1] and CFG['full'].contains(c): k = min(1, shore.distance(c) / 420); pr.append((c.x, c.y, math.atan2(e.y - c.y, e.x - c.x), 2.8 + (CFG['sea'] - 2.8) * k * k * (3 - 2 * k), wide))
                s += 50
    h.polylines('girder', gd); h.add('piers', np.array(pr, np.float32).ravel()); log('piers', len(pr)); h.save(outdir + '/horizon.json'); log('horizon blocks', len(R), 'decks', len(dk))
if __name__ == '__main__': main(*sys.argv[1:5])
