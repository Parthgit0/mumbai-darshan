"""The tune of the last film, and the joining of everything: python3 tools/film_final.py [--music] -> mumbai-darshan-final.mp4. Written here; the instruments are made from scratch."""
import numpy as np, subprocess, sys, os
from scipy.signal import butter, sosfilt, fftconvolve
SR = 48000; B = 31 / 60; D = 'work/film/'; OUT = 'mumbai-darshan-final.mp4'; rng = np.random.default_rng(11)
CUT = [('dive', 21), ('link', 8), ('gate', 7), ('walk', 5), ('lanes', 5), ('neck', 6), ('tank', 5), ('hill', 8), ('crowd', 5), ('bazaar', 6), ('chaiA', 3), ('chaiB', 3), ('pavA', 3), ('pavB', 3), ('ali', 6), ('rain', 5), ('rides', 5), ('marine', 7), ('rise', 18)]
AT = np.cumsum([0] + [b for _, b in CUT]); W = {n: (AT[i], AT[i + 1]) for i, (n, _) in enumerate(CUT)}; FR = [round(b * B * 60) for _, b in CUT]; TOTAL = sum(FR) / 60; N = int(TOTAL * SR)
buf = {k: np.zeros((N + SR * 6, 2)) for k in ('pluck', 'pad', 'bass', 'drum', 'flute', 'amb')}; T = lambda s: np.arange(int(s * SR)) / SR; hz = lambda m: 440 * 2 ** ((m - 69) / 12); flt = lambda x, k, f, o=2: sosfilt(butter(o, f, k, fs=SR, output='sos'), x)
def put(bus, beat, x, g=1., pan=0.):
    i = int(max(0, beat * B * SR)); x = x[:max(0, len(buf[bus]) - i)]; buf[bus][i:i + len(x), 0] += x * g * np.sqrt((1 - pan) / 2) * 1.41; buf[bus][i:i + len(x), 1] += x * g * np.sqrt((1 + pan) / 2) * 1.41
_pl = {}
def pluck(m, sec=1.6, bright=4200, damp=.9965):      # a struck string, like a santoor: two strings a hair apart
    if (m, sec, bright) in _pl: return _pl[m, sec, bright]
    out = 0
    for d in (-.0012, .0013):
        n = int(sec * SR); per = SR / (hz(m) * (1 + d)) - .5; L = int(per); fr = per - L; y = np.zeros(n + L + 2); y[:L] = flt(rng.uniform(-1, 1, L), 'low', bright, 1)
        for i in range(L + 2, n, L - 1): a = np.arange(i, i + min(L - 1, n - i)); y[a] += damp * ((1 - fr) * .5 * (y[a - L] + y[a - L - 1]) + fr * .5 * (y[a - L - 1] + y[a - L - 2]))
        out = out + y[:n]
    out = out / (np.abs(out).max() + 1e-9) * np.minimum(1, (sec - T(sec)[:len(out)]) * 20); _pl[m, sec, bright] = out; return out
def pad(ms, sec, lo=1500, att=1.2): t = T(sec); x = sum(sum(np.sin(2 * np.pi * hz(m) * k * (1 + d) * t + k * m) / k ** 1.5 for k in range(1, 6)) for m in ms for d in (-.0022, .0004, .0025)); return flt(x, 'low', lo) / (len(ms) * 3) * np.minimum(1, t / att) * np.minimum(1, (sec - t) / min(att, sec / 3))
def bass(m, sec): t = T(sec); f = hz(m); return np.tanh(1.4 * (np.sin(2 * np.pi * f * t) + .28 * np.sin(4 * np.pi * f * t))) * np.minimum(1, t * 160) * np.minimum(1, (sec - t) * 30) * np.exp(-t * 1.2)
def flute(m, sec, frm=None):     # bamboo: a round tone, breath, a slide into the note, a slow shake
    t = T(sec); f = hz(m) * (1 if frm is None else (hz(frm) / hz(m)) ** np.exp(-t * 22)); f = f * (1 + .006 * np.clip((t - .3) * 2, 0, 1) * np.sin(2 * np.pi * 5.1 * t)); ph = 2 * np.pi * np.cumsum(f) / SR; x = np.sin(ph) + .22 * np.sin(2 * ph) + .07 * np.sin(3 * ph) + .05 * flt(rng.standard_normal(len(t)), 'band', [1500, 6000]); return x * np.minimum(1, t * 14) * np.minimum(1, (sec - t) * 9) * .5
def kick(): t = T(.34); return np.sin(2 * np.pi * np.cumsum(46 + 92 * np.exp(-t * 34)) / SR) * np.exp(-t * 11) * np.minimum(1, t * 900)
def shake(v, d=.07): t = T(d); return v * flt(rng.standard_normal(len(t)), 'high', 6500) * np.minimum(1, t / .006) * np.exp(-t * 46)
def clap(): t = T(.22); return flt(rng.standard_normal(len(t)), 'band', [900, 5200]) * (np.exp(-t * 26) + .6 * np.exp(-np.abs(t - .012) * 300)) * .6
def tab(f, d=.22, bend=0): t = T(d); return (np.sin(2 * np.pi * np.cumsum(f * (1 + bend * np.exp(-t * 20))) / SR) + .4 * np.sin(2 * np.pi * f * 2.03 * t) * np.exp(-t * 16)) * np.exp(-t * 16) * np.minimum(1, t * 900)
def dha(): t = T(.42); return np.sin(2 * np.pi * np.cumsum(82 + 30 * np.exp(-t * 14)) / SR) * np.exp(-t * 7) * np.minimum(1, t * 600)
CH = {'Am': (45, [57, 60, 64, 71]), 'F': (41, [57, 60, 65, 67]), 'C': (48, [55, 60, 64, 67]), 'G': (43, [55, 59, 62, 69]), 'Dm': (38, [57, 62, 65, 69]), 'Em': (40, [55, 59, 64, 67])}
bars = [(1, 'F'), (5, 'C'), (9, 'G'), (13, 'Am'), (17, 'G')] + [(21 + 4 * i, c) for i, c in enumerate('F C G Am F C G Am F Am G Em F C G Am F C G'.split())] + [(97, 'G'), (99, 'F'), (103, 'C'), (107, 'G'), (111, 'C')]
bars = sorted({b: c for b, c in bars}.items()); bars = [q for q in bars if q[0] < 93] + [(b + 12, c) for b, c in bars if b >= 81] # three bars come twice, for the tea and the vada pav
end = lambda i: bars[i + 1][0] if i + 1 < len(bars) else 129.5
put('pad', 0, pad([33, 45, 52], 2.2, 900, .6), .5)
for i, (b, c) in enumerate(bars):
    r, v = CH[c]; L = (end(i) - b) * B; quiet = 46 <= b < 57 or b >= 111; full = 21 <= b < 111 and not quiet; put('pad', b, pad([r, r + 7] + v, L + .5, 900 + 70 * min(b, 21) if b < 21 else 1700, .5 if full else 1.0), .50 if quiet or b < 21 else .30)
    beats = int(round(end(i) - b)) if b < 123 else 3
    for q in range(beats * 2):      # strings run in eighths
        x = b + q / 2; a = [v[0], v[2], v[3], v[1], v[3], v[2], v[1], v[3]][q % 8] + 12
        g = .10 + .010 * min(x, 21) if b < 21 else .30 if full else .20
        if b < 9 and q % 2: continue
        put('pluck', x, pluck(a, 1.5), g * (1 if q % 2 == 0 else .72), -.45 + .9 * ((q * 3) % 8) / 7); put('pluck', x + .75, pluck(a, 1.2, 2400), g * .22, .5 - .9 * ((q * 3) % 8) / 7)
    if full:
        for q in range(beats): put('bass', b + q + (.0 if q % 4 != 3 else .0), bass(r if q % 4 < 3 else r + 7 if r < 45 else r - 5, .8 * B), .50 if q % 2 == 0 else .34)
        put('bass', b + 1.5, bass(r, .4 * B), .3)
    elif b >= 13: put('bass', b, bass(r, 2.4 * B), .34)
def groove(a, b, v=1.):
    for x in np.arange(a, b, 1.):
        k = int(round(x - 21)) % 4; put('drum', x, kick(), .85 * v)
        if k % 2: put('drum', x, clap(), .34 * v, .08)
        for q in range(4): put('drum', x + q / 4 + (.02 if q % 2 else 0), shake([.16, .07, .2, .08][q] * v), 1, .3)
        for off, y, g, p in {0: [(0, dha(), .5, -.1), (.5, tab(330), .2, .2), (.75, tab(415), .16, .25)], 1: [(0, tab(415), .24, .2), (.5, tab(330), .2, .2)], 2: [(.25, tab(370), .16, .25), (.5, dha(), .4, -.1), (.75, tab(415), .18, .2)], 3: [(0, tab(330), .24, .2), (.25, tab(415), .14, .25), (.5, tab(440), .2, .2), (.75, tab(330, bend=.4), .2, .15)]}[k]: put('drum', x + off, y, g * v, p)
def fill(b): [put('drum', b + q / 4, tab([330, 370, 415, 495][q], .2), .24 + .07 * q, .2 - .1 * q) for q in range(4)]
groove(21, 45); groove(57, 110)
for x in np.arange(9, 20, 1.): put('drum', x, kick(), .10 + .035 * (x - 9)); [put('drum', x + q / 4, shake(.03 + .008 * (x - 9)), 1, .3) for q in range(4)] if x >= 13 else 0
for b in (20, 45, 56, 92, 110): fill(b)
def rush(b0, b1, g): t = T((b1 - b0) * B); n = len(t); u = t / t[-1]; x = rng.standard_normal(n); y = flt(x, 'band', [300, 1800]) * (1 - u) + flt(x, 'band', [1400, 9000]) * u; put('drum', b0, y * u ** 2.6 * np.minimum(1, (t[-1] - t) * 60), g)
def land(b, g=.5): t = T(2.2); put('drum', b, (np.sin(2 * np.pi * np.cumsum(38 + 50 * np.exp(-t * 9)) / SR) * np.exp(-t * 2.4) + .20 * flt(rng.standard_normal(len(t)), 'low', 3000) * np.exp(-t * 3.4)) * np.minimum(1, t * 300), g)
rush(6, 14, .13); rush(17, 21, .12); land(21, .6); rush(36, 38, .07); rush(54, 57, .12); land(57, .55); rush(86, 88, .06); rush(109, 111, .10); land(111, .5)
M = [(3, 1.8, 72), (5, 1, 76), (6, 2.6, 79), (9, 1, 74), (10, 1, 76), (11, 1.8, 71), (13, 1, 72), (14, 2.4, 76), (17, 1, 74), (18, 2.6, 71),
     (25, 1, 76), (26, .5, 79), (26.5, 1.4, 76), (29, 1, 74), (30, .5, 76), (30.5, 1.3, 71), (33, 1, 72), (34, .5, 74), (34.5, .5, 76), (35, 1.8, 81), (37, .5, 81), (37.5, 1.2, 79), (39, .5, 77), (39.5, 1.3, 76), (41, 1, 79), (42, 1, 76), (43, 1.8, 72),
     (46.4, 2.4, 74), (49, 1, 76), (50, 2.8, 81), (53, 1, 79), (54, .9, 77), (55, 1.7, 76),
     (57, 1.5, 83), (58.5, .5, 81), (59, 1.7, 79), (61, 1, 79), (62, .5, 81), (62.5, 1.5, 76), (65, .5, 74), (65.5, .5, 76), (66, 1, 79), (67, 1.8, 76), (69, 1, 81), (70, .5, 79), (70.5, 1.3, 77), (73, 1, 74), (74, .9, 71),
     (77, 1, 76), (78, .5, 79), (78.5, 1.3, 84), (81, 1, 83), (82, .5, 81), (82.5, 1.3, 79), (85, .5, 81), (85.5, .5, 79), (86, .5, 76), (86.5, 1.4, 81), (89, 1, 81), (90, .5, 84), (90.5, 1.4, 81), (93, 1, 79), (94, .5, 81), (94.5, 1.3, 88), (97, 1.8, 86),
     (100, 1, 81), (101, 1.9, 84), (103, 1, 83), (104, 2.6, 79), (107, 1, 81), (108, 1, 79), (109, 1.9, 74), (111.4, 4.5, 76)]
M = [q for q in M if q[0] < 93] + [(b + 12, l, m + (0 if b >= 93 else 12 if m < 78 else 0)) for b, l, m in M if b >= 81]
was = None
for b, l, m in M: put('flute', b, flute(m, l * B * .97, was if was and abs(was - m) < 6 else None), .26 if 21 <= b < 46 or 57 <= b < 99 else .30, .06); was = m
[put('pluck', 123 + i * .10, pluck(m, 3.4), .34, -.4 + .12 * i) for i, m in enumerate((48, 55, 60, 64, 67, 72, 76, 79))]; put('bass', 123, bass(36, 4 * B), .5)
# the town under it, far back
def under(n, x, g, fade=.3): a, b = [q * B for q in W[n]]; m = int((b - a) * SR); e = np.minimum(1, np.minimum(np.arange(m), np.arange(m)[::-1]) / (fade * SR)); i = int(a * SR); buf['amb'][i:i + m] += (x[:, :m] * e).T * g
def noise(n, k, f): a, b = W[n]; return flt(rng.standard_normal((2, int((b - a) * B * SR) + 99)), k, f)
sea = lambda n: noise(n, 'band', [160, 1400]) * (.55 + .45 * np.sin(2 * np.pi * np.arange(int((W[n][1] - W[n][0]) * B * SR) + 99) / SR / 4.1))
for n in ('neck', 'tank', 'gate', 'link', 'marine'): under(n, sea(n), .12)
for n in ('crowd', 'bazaar', 'ali', 'hill', 'lanes', 'walk', 'rides'): under(n, noise(n, 'band', [80, 560]), .07)
for n in ('chaiB', 'pavA', 'pavB', 'chaiA'): under(n, noise(n, 'band', [80, 560]), .06, .05)
def hiss(n, o, d, k, g): t = T(d); put('amb', W[n][0] + o, flt(rng.standard_normal(len(t)), 'band', k) * np.minimum(1, t * 14) * np.minimum(1, (d - t) * 10), g, .05)
hiss('chaiA', .3, 1.45, [700, 2400], .16); hiss('chaiB', 1.15, .55, [1200, 3200], .15); [hiss('pavB', .92 + .07 * i, .05, [500, 2400], .22) for i in range(3)]; [hiss('pavB', 1.9 + .55 * i, .09, [250, 600], .10) for i in range(2)]
under('rain', noise('rain', 'band', [600, 5200]), .10); under('rain', noise('rain', 'band', [120, 700]), .10)
def horn(f, d): t = T(d); return flt(sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 9)) + sum(np.sin(2 * np.pi * f * 1.26 * k * t) / k for k in range(1, 7)), 'band', [350, 2400]) * np.minimum(1, t * 60) * np.minimum(1, (d - t) * 40)
for n, o, f, p in (('crowd', 1.7, 392, .5), ('bazaar', 3.1, 440, -.5), ('rain', 2.3, 350, .4), ('ali', 2.6, 330, -.4)): [put('amb', W[n][0] + o + k, horn(f, .12), .03, p) for k in (0, .34)]
for k in (0, .3): t = T(1.4); put('amb', W['lanes'][0] + 1.6 + k, sum(np.sin(2 * np.pi * f * t) * np.exp(-t * q) for f, q in ((2093, 4), (4310, 7), (5870, 11))) * np.minimum(1, t * 900), .04, .1)
t = T(2.6); ir = np.stack([flt(rng.standard_normal(len(t)), 'band', [240, 5500]) * np.exp(-t * 2.6) for _ in range(2)], 1); ir /= np.sqrt((ir ** 2).sum(0)); G = dict(pluck=.9, pad=.85, bass=.8, drum=.78, flute=.95)
duck = np.ones(len(buf['pad']))
for x in [*np.arange(21, 45), *np.arange(57, 110)]: i = int(x * B * SR); m = int(.32 * SR); duck[i:i + m] = np.minimum(duck[i:i + m], .55 + .45 * np.linspace(0, 1, m) ** .7)
buf['pad'] *= duck[:, None]; buf['bass'] *= (.4 + .6 * duck)[:, None]; dry = sum(buf[k] * g for k, g in G.items()); wet = buf['flute'] * .5 + buf['pluck'] * .30 + buf['pad'] * .22 + flt(buf['drum'].T, 'high', 400).T * .09
mus = dry[:N] + np.stack([fftconvolve(wet[:, c], ir[:, c])[:N] for c in range(2)], 1) * .55; mus = flt(mus.T, 'high', 30).T; mus = np.tanh(mus / np.percentile(np.abs(mus), 99.6) * .8) * .85; x = mus + buf['amb'][:N]; f = int(1.6 * SR); x[-f:] *= np.linspace(1, 0, f)[:, None] ** 1.4; x[:int(.05 * SR)] *= np.linspace(0, 1, int(.05 * SR))[:, None]; x /= np.abs(x).max() / .9; x.astype('<f4').tofile(D + 'final.f32'); print('music', round(TOTAL, 1), 's')
for n in ('dive', 'crowd', 'hill', 'neck', 'link', 'gate', 'marine', 'rise'): a, b = [int(q * B * SR) for q in W[n]]; print(n, 'rms', round(20 * np.log10(np.sqrt((x[a:b] ** 2).mean())), 1), end='  ')
if '--music' in sys.argv: subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', D + 'final.f32', D + 'final.wav']); sys.exit()
parts = sum([['-i', f'{D}final-{n}.mp4'] for n, _ in CUT], []); fc = ''.join(f'[{i}:v]trim=end_frame={n},setpts=PTS-STARTPTS,scale=in_range=pc:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1[v{i}];' for i, n in enumerate(FR)) + ''.join(f'[v{i}]' for i in range(len(CUT))) + f'concat=n={len(CUT)}:v=1:a=0,fade=in:0:20,fade=out:{sum(FR) - 34}:34[v];[{len(CUT)}:a]loudnorm=I=-15:TP=-2.5:LRA=9[a]'
subprocess.run(['ffmpeg', '-y', '-v', 'error', *parts, '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', D + 'final.f32', '-filter_complex', fc, '-map', '[v]', '-map', '[a]', '-r', '60', '-c:v', 'libx264', '-crf', '18', '-maxrate', '20M', '-bufsize', '40M', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', '-t', f'{TOTAL:.3f}', OUT]); print(OUT, os.path.getsize(OUT) // 10 ** 6, 'MB')
