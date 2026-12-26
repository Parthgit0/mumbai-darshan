"""The tune of the film and the joining of everything: python3 tools/film_music.py [--music] -> mumbai-darshan.mp4
A light swing, as the dance bands of old Bombay played it: guitar on the off-beats, a walking bass, clarinet and harmonium. Written here."""
import numpy as np, subprocess, sys, os
from scipy.signal import butter, sosfilt, fftconvolve
SR = 48000; CITY = '--city' in sys.argv; B = 31 / 60 if CITY else 60 / 104; BPM = 60 / B; D = 'work/film/'; OUT = 'mumbai-darshan-city.mp4' if CITY else 'mumbai-darshan.mp4'; PRE = 'city-' if CITY else ''; rng = np.random.default_rng(7)
CUT = [('sea', 8), ('start', 6), ('taj', 6), ('stalls', 8), ('map', 6), ('oval', 8), ('tower', 4), ('rain', 8), ('night', 8), ('lights', 6), ('card', 12)]
if CITY: CUT = [('bay', 6), ('coupe', 6), ('gate', 6), ('stroll', 6), ('rides', 6), ('moto', 6), ('map', 5), ('band', 6), ('lanes', 6), ('rain', 5), ('taxi', 6), ('night', 6), ('card', 10)]
AT = np.cumsum([0] + [b for _, b in CUT]); FR = [round(b * B * 60) for _, b in CUT]; TOTAL = sum(FR) / 60; N = int(TOTAL * SR)
buf = {k: np.zeros((N + SR * 5, 2)) for k in ('gtr', 'bass', 'clar', 'harm', 'perc', 'amb')}; T = lambda s: np.arange(int(s * SR)) / SR; hz = lambda m: 440 * 2 ** ((m - 69) / 12); flt = lambda x, k, f, o=2: sosfilt(butter(o, f, k, fs=SR, output='sos'), x)
swing = lambda b: np.floor(b) + ((b % 1) * 1.3 if b % 1 <= .5 else .65 + (b % 1 - .5) * .7)     # the second eighth comes late
def put(bus, beat, x, g=1., pan=0., sw=True):
    i = int(max(0, (swing(beat) if sw else beat) * B * SR)); x = x[:max(0, len(buf[bus]) - i)]; buf[bus][i:i + len(x), 0] += x * g * np.sqrt((1 - pan) / 2) * 1.41; buf[bus][i:i + len(x), 1] += x * g * np.sqrt((1 + pan) / 2) * 1.41
def pluck(m, sec, bright=3400, damp=.995):
    n = int(sec * SR); per = SR / hz(m) - .5; L = int(per); fr = per - L; y = np.zeros(n + L + 2); y[:L] = flt(rng.uniform(-1, 1, L), 'low', bright, 1); y[:L] -= np.roll(y[:L], int(L * .2)) * .8
    for i in range(L + 2, n, L - 1): a = np.arange(i, i + min(L - 1, n - i)); y[a] += damp * ((1 - fr) * .5 * (y[a - L] + y[a - L - 1]) + fr * .5 * (y[a - L - 1] + y[a - L - 2]))
    y = y[:n]; return y / (np.abs(y).max() + 1e-9) * np.minimum(1, (sec - T(sec)[:n]) * 40)
def clar(m, sec, frm=None):      # odd partials, a soft tongue, a slow shake on long notes
    t = T(sec); f = hz(m) * (1 if frm is None else (hz(frm) / hz(m)) ** np.exp(-t * 34)); f = f * (1 + .005 * np.clip((t - .25) * 3, 0, 1) * np.sin(2 * np.pi * 5.3 * t)); ph = 2 * np.pi * np.cumsum(f) / SR; b = .55 + .45 * np.minimum(1, t * 9)
    x = np.sin(ph) + .42 * b * np.sin(3 * ph) + .22 * b * np.sin(5 * ph) + .07 * np.sin(2 * ph) + .08 * b * np.sin(7 * ph); return flt(x, 'low', 3600) * np.minimum(1, t * 45) * np.minimum(1, (sec - t) * 28) * (.9 + .1 * np.exp(-t * 5)) * .55
def harm(ms, sec): t = T(sec); x = sum(sum(np.sin(2 * np.pi * hz(m) * k * (1 + d) * t + k) / k ** 1.25 for k in range(1, 7)) for m in ms for d in (-.0011, .0012)); return flt(x, 'band', [180, 2600]) / 9 * np.minimum(1, t * 7) * np.minimum(1, (sec - t) * 7)
def bass(m, sec): t = T(sec); f = hz(m); return (np.sin(2 * np.pi * f * t) + .4 * np.sin(4 * np.pi * f * t) * np.exp(-t * 6) + .15 * flt(rng.standard_normal(len(t)), 'low', 900) * np.exp(-t * 90)) * np.minimum(1, t * 220) * np.exp(-t * 2.6) * np.minimum(1, (sec - t) * 30)
def brush(v, d=.12): t = T(d); return v * flt(rng.standard_normal(len(t)), 'band', [2500, 9500]) * np.minimum(1, t / .012) * np.exp(-t * 26)
def tabla(f, d=.24): t = T(d); return (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 2.02 * t) * np.exp(-t * 14)) * np.exp(-t * 15) * np.minimum(1, t * 900)
def dha(): t = T(.4); return np.sin(2 * np.pi * np.cumsum(74 + 34 * np.exp(-t * 16)) / SR) * np.exp(-t * 8) * np.minimum(1, t * 700)
C = {'G': (43, [55, 59, 62, 64]), 'E': (40, [56, 59, 62, 64]), 'A': (45, [55, 57, 61, 64]), 'D': (38, [54, 57, 60, 62]), 'C': (48, [55, 60, 64, 67]), 'Cm': (48, [55, 60, 63, 67]), 'Em': (40, [55, 59, 62, 64]), 'B': (47, [57, 59, 63, 66])}
SEQ = 'G E A D G E A D C Cm G E A D G G C Cm G E A D G E A D G C G D G G G G G G G G G G'.split()      # two beats each
def comp(b, ch, g=1.):
    r, v = C[ch]; put('bass', b, bass(r, .95 * B), .62); put('bass', b + 1, bass(r + (7 if r < 45 else -5), .9 * B), .5)
    for q in (0, 1):
        for i, m in enumerate(v): put('gtr', b + q + i * .012, pluck(m + 12, .20 if q else .13, 3800), g * (.30 if q else .17), -.38 + .08 * i)
    put('gtr', b + 1.5, pluck(v[2] + 12, .12), g * .12, -.2); put('perc', b, brush(.5), .5, .25); put('perc', b + 1, brush(1.), .6, .25); put('perc', b + 1.5, brush(.45, .07), .5, .25)
# opening on the water: harmonium, a few strings, the clarinet alone
put('harm', 0, harm([43, 55, 59, 62], 4.2 * B), .5, .1); put('harm', 4, harm([45, 55, 57, 61], 2.1 * B), .5, .1); put('harm', 6, harm([38, 54, 57, 60], 1.9 * B), .5, .1)
for b, ch in ((0, 'G'), (2, 'E'), (4, 'A'), (6, 'D')): [put('gtr', b + i * .06, pluck(m + 12, 1.9), .3, -.3 + .15 * i) for i, m in enumerate(C[ch][1])]
[put('perc', 7 + q * .25, tabla(300 + 40 * q), .3 + .1 * q, .1, False) for q in range(4)]
for k, ch in enumerate(SEQ[4:]):
    b = 8 + 2 * k
    if b >= AT[-1] - 8: break
    comp(b, ch); wet = False
    if b >= AT[3]: put('perc', b, dha(), .5, -.05); put('perc', b + .5, tabla(392), .22, .12); put('perc', b + 1, tabla(294), .34, .12); put('perc', b + 1.5, tabla(392), .26, .12)
    if AT[4] <= b < AT[6] or b >= AT[8]: put('harm', b, harm([m for m in C[ch][1]], 1.95 * B), .22, .3)
# the melody, in eighths: (beat, length, note)
M = [(1, .5, 74), (1.5, .5, 76), (2, 1.6, 80), (4, .5, 79), (4.5, .5, 76), (5, 1, 73), (6, .5, 74), (6.5, .5, 72), (7, 1, 69),
     (8, 1, 71), (9, .5, 74), (9.5, .5, 71), (10, .5, 68), (10.5, .5, 71), (11, 1, 76), (12, 1, 73), (13, .5, 76), (13.5, .5, 73), (14, .5, 72), (14.5, .5, 69), (15, 1, 66),
     (16, .5, 67), (16.5, .5, 71), (17, .5, 74), (17.5, .5, 71), (18, 1.4, 80), (20, .5, 79), (20.5, .5, 76), (21, .5, 73), (21.5, .5, 76), (22, 1, 74), (23, .5, 72), (23.5, .5, 74),
     (24, 1.5, 76), (25.5, .5, 79), (26, 1.5, 75), (27.5, .5, 72), (28, 1, 74), (29, .5, 71), (29.5, .5, 74), (30, 1, 80), (31, 1, 76),
     (32, .5, 73), (32.5, .5, 76), (33, 1, 79), (34, .5, 78), (34.5, .5, 76), (35, 1, 74), (36, 1.6, 79), (38, .5, 74), (38.5, .5, 76), (39, .5, 79), (39.5, .5, 83),
     (40, 1.5, 84), (41.5, .5, 83), (42, 1.5, 79), (43.5, .5, 75), (44, 1, 74), (45, .5, 79), (45.5, .5, 74), (46, 1, 76), (47, 1, 80),
     (48, .5, 81), (48.5, .5, 79), (49, 1, 76), (50, .5, 78), (50.5, .5, 81), (51, 1, 78), (52, 1.5, 79), (53.5, .5, 74), (54, .5, 76), (54.5, .5, 80), (55, 1, 83),
     (56, .5, 81), (56.5, .5, 85), (57, 1, 81), (58, .5, 78), (58.5, .5, 81), (59, 1, 74), (60, 1.6, 83), (62, .5, 84), (62.5, .5, 81), (63, 1, 79),
     (64, 1, 79), (65, .5, 83), (65.5, .5, 79), (66, 1, 78), (67, .5, 74), (67.5, .5, 78), (68, 1.8, 79)]
was = None
for b, l, m in M: put('clar', b, clar(m, l * B * .94, was if l >= 1 else None), .40, .08); was = m
# home
E = float(AT[-1] - 12)
for b, ch in ((E + 4, 'C'), (E + 5, 'Cm'), (E + 6, 'G'), (E + 7, 'E'), (E + 8, 'A'), (E + 9, 'D')): [put('gtr', b + i * .03, pluck(m + 12, 1.1), .34, -.3 + .15 * i) for i, m in enumerate(C[ch][1])]; put('bass', b, bass(C[ch][0], .95 * B), .6); put('perc', b + .5, brush(.7), .5, .25)
for b, l, m in ((4, 1, 76), (5, 1, 75), (6, .5, 74), (6.5, .5, 71), (7, 1, 68), (8, .5, 69), (8.5, .5, 73), (9, 1, 72), (10, 1.9, 71)): put('clar', E + b, clar(m, l * B * .95), .38, .08)
[put('gtr', E + 10 + i * .09, pluck(m, 2.6), .36, -.3 + .1 * i) for i, m in enumerate((43, 55, 59, 62, 67, 71, 74))]; put('bass', E + 10, bass(43, 1.8 * B), .7); put('harm', E + 10, harm([55, 59, 62], 2 * B), .4)
# the town under it: water, rain, a few horns and a bell, all far back
where = {n: (AT[i] * B, AT[i + 1] * B) for i, (n, _) in enumerate(CUT)}; noise = lambda s, k, f: flt(rng.standard_normal((2, int(s * SR))), k, f)
def under(n, x, g, fade=.25): a, b = where[n]; m = int((b - a) * SR); e = np.minimum(1, np.minimum(np.arange(m), np.arange(m)[::-1]) / (fade * SR)); i = int(a * SR); buf['amb'][i:i + m] += (x[:, :m] * e).T * g
for n in (('bay', 'gate', 'band', 'card') if CITY else ('sea', 'card', 'lights')): a, b = where[n]; t = T(b - a + .1); under(n, noise(b - a + .1, 'band', [180, 1500]) * (.55 + .45 * np.sin(2 * np.pi * t / 4.2)), .16)
for n in (('coupe', 'taxi', 'stroll', 'moto', 'lanes', 'night') if CITY else ('start', 'taj', 'stalls', 'oval', 'night')): a, b = where[n]; under(n, noise(b - a + .1, 'band', [70, 520]), .10)
a, b = where['rain']; under('rain', noise(b - a + .1, 'band', [500, 5200]), .10); under('rain', noise(b - a + .1, 'band', [120, 700]), .12)
def horn(f, d): t = T(d); return flt(sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 9)) + sum(np.sin(2 * np.pi * f * 1.26 * k * t) / k for k in range(1, 7)), 'band', [350, 2400]) * np.minimum(1, t * 60) * np.minimum(1, (d - t) * 40)
for n, off, f, p in (('taxi', 1.0, 330, .4), ('stroll', 1.7, 392, .6), ('rain', 1.5, 350, -.5), ('lanes', 2.1, 440, .4)) if CITY else (('start', 1.1, 392, .6), ('stalls', 1.6, 330, -.6), ('stalls', 3.4, 440, .5), ('rain', 2.1, 350, .6), ('night', 1.2, 392, -.5), ('night', 3.3, 300, .5)):
    for k in (0, .19): put('amb', (where[n][0] + off + k) / B, horn(f, .13), .035, p, False)
for k in (0, .16): t = T(1.4); put('amb', (where['lanes' if CITY else 'taj'][0] + 1.3 + k) / B, sum(np.sin(2 * np.pi * f * t) * np.exp(-t * q) for f, q in ((2093, 4), (4310, 7), (5870, 11))) * np.minimum(1, t * 900), .05, .1, False)
t = T(1.6); ir = np.stack([flt(rng.standard_normal(len(t)), 'band', [260, 5000]) * np.exp(-t * 4) for _ in range(2)], 1); ir /= np.sqrt((ir ** 2).sum(0)); G = dict(gtr=1.1, bass=.95, clar=.85, harm=.75, perc=.62); dry = sum(buf[k] * g for k, g in G.items()); wet = buf['clar'] * .4 + buf['gtr'] * .22 + buf['harm'] * .25 + buf['perc'] * .08
mus = dry[:N] + np.stack([fftconvolve(wet[:, c], ir[:, c])[:N] for c in range(2)], 1) * .5; mus = flt(mus.T, 'high', 36).T; mus = np.tanh(mus / np.percentile(np.abs(mus), 99.7) * .85) * .8; x = mus + buf['amb'][:N] * 1.0; f = int(.9 * SR); x[-f:] *= np.linspace(1, 0, f)[:, None] ** 1.5; x /= np.abs(x).max() / .9; x.astype('<f4').tofile(D + 'sound.f32'); rms = lambda v: 20 * np.log10(np.sqrt((v ** 2).mean()) + 1e-9); print('sound', round(TOTAL, 2), 's', {k: round(rms(v[:N] * G.get(k, 1)), 1) for k, v in buf.items()})
if '--music' in sys.argv: sys.exit()
open(D + 'list.txt', 'w').write(''.join(f"file '{PRE}{n}.mp4'\n" for n, _ in CUT)); parts = sum([['-i', D + PRE + n + '.mp4'] for n, _ in CUT], []); fc = ''.join(f'[{i}:v]trim=end_frame={n},setpts=PTS-STARTPTS[v{i}];' for i, n in enumerate(FR)) + ''.join(f'[v{i}]' for i in range(len(CUT))) + f'concat=n={len(CUT)}:v=1:a=0,fade=in:0:20,fade=out:{sum(FR) - 24}:24[v];[{len(CUT)}:a]loudnorm=I=-14.5:TP=-1.2:LRA=9[a]'
subprocess.run(['ffmpeg', '-y', '-v', 'error', *parts, '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', D + 'sound.f32', '-filter_complex', fc, '-map', '[v]', '-map', '[a]', '-r', '60', '-c:v', 'libx264', '-crf', '20', '-maxrate', '15M', '-bufsize', '30M', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', OUT], check=True); print(os.path.getsize(OUT) / 1e6, 'MB')
