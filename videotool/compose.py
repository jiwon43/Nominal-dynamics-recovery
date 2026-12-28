"""Side-by-side comparison video (without EID | with EID) with tracked tilt and a synced plot.
Usage: python3 compose.py config.json out.mp4
config: {"left": {"video":..., "track":..., "label":"Without EID"},
         "right": {...}, "pulse_label": "3 V pulse", "pulse_t": 7.0, "pulse_dur": 0.1,
         "t0": -0.5, "t1": 10.0, "replay": [6.6, 8.6], "replay_speed": 0.5,
         "catch_t": 1.9, "outcome": {"left": ["Balance lost", 7.3], "right": ["Recovered", 8.0]}}
Experiment time t = video time - detected swing-up start (from track.py)."""
import sys, json, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont

cfg = json.load(open(sys.argv[1])); OUT = sys.argv[2]
FPS = 30
CROP = cfg.get('crop_y', 180)          # top of the 1080x1620 crop in source pixels
PULSE = cfg.get('pulse_t') is not None
PW, PH = 560, 840                 # each video panel
GAP, M = 16, 8
GH = 300                          # plot height
CW = M * 2 + PW * 2 + GAP
CH = M + PH + 12 + GH + M
BG = (11, 12, 14)
COL = {'left': tuple(cfg['left'].get('color', (168, 176, 190))), 'right': tuple(cfg['right'].get('color', (255, 90, 115)))}
F = '/usr/share/fonts/opentype/inter/'
def font(w, s): return ImageFont.truetype(F + ('Inter-%s.otf' % w), s)
fBig, fMid, fSm, fXs = font('SemiBold', 44), font('Medium', 22), font('Medium', 17), font('Regular', 15)

def load(side):
    c = cfg[side]; tr = json.load(open(c['track']))
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', c['video'], '-vf',
                        f'fps={FPS},crop=1080:1620:0:{CROP},scale={PW}:{PH}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                       capture_output=True, check=True).stdout
    fr = np.frombuffer(p, np.uint8).reshape(-1, PH, PW, 3)
    return dict(frames=fr, rows=tr['rows'], start=c.get('start', tr['start']), label=c['label'])

S = {k: load(k) for k in ('left', 'right')}

def tilt(row):
    if row and row['cy'] < cfg.get('upright_cy', 480) and row['L'] > cfg.get('min_len', 380):
        return math.degrees(math.atan2(row['dx'], -row['dy']))
    return None

def at(side, t):
    s = S[side]; k = int(round((t + s['start']) * FPS)); k = max(0, min(k, len(s['frames']) - 1))
    return s['frames'][k], s['rows'][k] if k < len(s['rows']) else None

t0, t1 = cfg['t0'], cfg['t1']
ts = np.arange(t0, t1 + 1e-9, 1 / FPS)
series = {k: [tilt(at(k, t)[1]) for t in ts] for k in S}
for k in series:                                  # optional: stop the trace after a loss of balance
    sp = cfg[k].get('stop_plot')
    if sp is not None:
        series[k] = [None if t > sp else v for t, v in zip(ts, series[k])]
for k in series:                                  # keep only runs of >= 6 valid frames (drops swing-through hits)
    v = series[k]; i = 0
    while i < len(v):
        if v[i] is None: i += 1; continue
        j = i
        while j < len(v) and v[j] is not None and abs(v[j]) <= 40: j += 1
        if j - i < 6:
            for q in range(i, max(j, i + 1)): v[q] = None
        i = max(j, i + 1)

# ---- plot geometry and static background
PX0, PX1 = M + 64, CW - M - 24
PY0, PY1 = M + PH + 12 + 56, M + PH + 12 + GH - 40
YR = float(cfg.get('y_range', 20))
def gx(t): return PX0 + (t - t0) / (t1 - t0) * (PX1 - PX0)
def gy(a): return PY0 + (YR - max(-YR, min(YR, a))) / (2 * YR) * (PY1 - PY0)

base = Image.new('RGB', (CW, CH), BG)
d = ImageDraw.Draw(base)
d.text((PX0, M + PH + 12 + 14), 'Pendulum tilt seen by the camera (°)', font=fSm, fill=(220, 222, 228))
d.text((PX0, M + PH + 12 + 34), 'tracked from the video, approximate', font=fXs, fill=(130, 136, 146))
lx = PX1
for side in ('right', 'left'):
    w = d.textlength(S[side]['label'], font=fSm); lx -= w
    d.text((lx, M + PH + 12 + 16), S[side]['label'], font=fSm, fill=COL[side]); lx -= 26
    d.line([(lx, M + PH + 12 + 27), (lx + 18, M + PH + 12 + 27)], fill=COL[side], width=3); lx -= 22
if PULSE:
  pa, pb = gx(cfg['pulse_t']), gx(cfg['pulse_t'] + max(cfg['pulse_dur'], 0.08))
  d.rectangle([pa - 2, PY0, pb + 2, PY1], fill=(52, 56, 64))
  d.text((pa - 8 - d.textlength(cfg['pulse_label'], font=fXs), PY0 + 2), cfg['pulse_label'], font=fXs, fill=(200, 204, 212))
for a in [YR * f for f in (-1, -0.5, 0, 0.5, 1)]:
    a = int(a) if float(a).is_integer() else a
    y = gy(a); d.line([(PX0, y), (PX1, y)], fill=(40, 43, 49) if a else (70, 74, 82), width=1)
    d.text((PX0 - 12 - d.textlength(str(a), font=fXs), y - 9), str(a), font=fXs, fill=(130, 136, 146))
for t in range(0, int(t1) + 1):
    x = gx(t); d.line([(x, PY1), (x, PY1 + 5)], fill=(90, 94, 102))
    d.text((x - d.textlength(str(t), font=fXs) / 2, PY1 + 8), str(t), font=fXs, fill=(130, 136, 146))
d.text((PX1 - d.textlength('time since swing-up start (s)', font=fXs), PY1 + 8 + 0), '', font=fXs)
d.text((PX1 - d.textlength('time since swing-up start (s)', font=fXs), PY1 + 26), 'time since swing-up start (s)', font=fXs, fill=(130, 136, 146))

def polyline(draw, side, upto, color, width):
    seg = []
    for t, a in zip(ts, series[side]):
        if t > upto: break
        if a is None or abs(a) > YR * 1.5:
            if len(seg) > 1: draw.line(seg, fill=color, width=width, joint='curve')
            seg = []; continue
        seg.append((gx(t), gy(a)))
    if len(seg) > 1: draw.line(seg, fill=color, width=width, joint='curve')

dimmed = base.copy(); dd = ImageDraw.Draw(dimmed)
for side in ('left', 'right'):
    c = COL[side]; polyline(dd, side, t1, tuple(int(v * 0.32 + b * 0.68) for v, b in zip(c, BG)), 2)

def chip(draw, xy, text, color, fnt=fSm, pad=8, fill=(0, 0, 0, 170)):
    x, y = xy; w = draw.textlength(text, font=fnt)
    draw.rounded_rectangle([x, y, x + w + pad * 2 + 16, y + 32], 8, fill=fill)
    draw.ellipse([x + pad, y + 11, x + pad + 10, y + 21], fill=color)
    draw.text((x + pad + 16, y + 6), text, font=fnt, fill=(240, 240, 242))

def panel_overlay(img, side, t, row, ox):
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); d2 = ImageDraw.Draw(ov)
    c = COL[side]; a = tilt(row)
    if cfg[side].get('stop_plot') is not None and t > cfg[side]['stop_plot']: a = None
    sc = PW / 540
    if a is not None:
        if 'bx' in row:
            px = row['bx'] * sc + ox; py = (row['by'] - CROP / 2) * sc + M
            L = math.hypot(row['tx'] - row['bx'], row['ty'] - row['by']) * sc
        else:
            px = (row['cx'] - row['dx'] * row['L'] / 2) * sc + ox; py = (row['cy'] - row['dy'] * row['L'] / 2 - CROP / 2) * sc + M
            L = row['L'] * sc
        for k in range(0, int(L), 14):          # dashed vertical reference
            d2.line([(px, py - k), (px, py - min(k + 7, L))], fill=(255, 255, 255, 200), width=2)
        d2.line([(px, py), (px + row['dx'] * L, py + row['dy'] * L)], fill=c + (230,), width=3)
        d2.ellipse([px - 6, py - 6, px + 6, py + 6], fill=(255, 255, 255, 255))
    # tilt readout
    txt = '—' if a is None else f'{a:+.1f}°'
    d2.rounded_rectangle([ox + 12, M + 12, ox + 190, M + 92], 10, fill=(0, 0, 0, 150))
    d2.text((ox + 24, M + 16), txt, font=fBig, fill=c + (255,))
    d2.text((ox + 26, M + 68), 'tilt, camera view', font=fXs, fill=(200, 204, 212, 255))
    tt = f't = {max(t, 0):.2f} s'
    w = d2.textlength(tt, font=fMid)
    d2.rounded_rectangle([ox + PW - w - 36, M + 12, ox + PW - 12, M + 50], 10, fill=(0, 0, 0, 150))
    d2.text((ox + PW - w - 24, M + 18), tt, font=fMid, fill=(240, 240, 242, 255))
    chip(d2, (ox + 12, M + PH - 46), S[side]['label'], c, fnt=fMid if False else fSm)
    # phase banner
    pt, pdur = cfg.get('pulse_t') or 1e9, cfg.get('pulse_dur', 0)
    oc_txt, oc_t = cfg.get('outcome', {}).get(side, ['', 1e9])
    if t < cfg['catch_t']: ph, pc = 'Swing-up', (150, 156, 166)
    elif not PULSE: ph, pc = cfg.get('balance_label', 'Balancing with the RL policy'), (150, 156, 166)
    elif t < pt: ph, pc = 'Balancing with the RL policy', (150, 156, 166)
    elif t < pt + 0.45: ph, pc = cfg['pulse_label'] + ' applied', (255, 255, 255)
    elif t >= oc_t: ph, pc = oc_txt, c
    else: ph, pc = 'After the pulse', (150, 156, 166)
    w = d2.textlength(ph, font=fMid)
    d2.rounded_rectangle([ox + PW - w - 36, M + PH - 52, ox + PW - 12, M + PH - 12], 10, fill=(0, 0, 0, 170))
    d2.text((ox + PW - w - 24, M + PH - 46), ph, font=fMid, fill=pc + (255,))
    if pt <= t < pt + 0.3:                       # pulse flash
        al = int(230 * (1 - (t - pt) / 0.3))
        d2.rectangle([ox + 2, M + 2, ox + PW - 3, M + PH - 3], outline=(255, 255, 255, al), width=6)
    img.alpha_composite(ov)

def frame(t, replay=None):
    img = dimmed.copy().convert('RGBA')
    for i, side in enumerate(('left', 'right')):
        ox = M + i * (PW + GAP)
        fr, row = at(side, t)
        img.paste(Image.fromarray(fr), (ox, M))
        panel_overlay(img, side, t, row, ox)
    d = ImageDraw.Draw(img)
    for side in ('left', 'right'): polyline(d, side, t, COL[side], 3)
    x = gx(t); d.line([(x, PY0), (x, PY1)], fill=(230, 232, 236), width=1)
    for side in ('left', 'right'):
        a = series[side][min(int(round((t - t0) * FPS)), len(ts) - 1)]
        if a is not None and abs(a) <= YR:
            d.ellipse([x - 5, gy(a) - 5, x + 5, gy(a) + 5], fill=COL[side])
    if replay:
        w = d.textlength(replay, font=fMid)
        cx = CW / 2
        d.rounded_rectangle([cx - w / 2 - 16, M + 110, cx + w / 2 + 16, M + 150], 10, fill=(255, 255, 255))
        d.text((cx - w / 2, M + 116), replay, font=fMid, fill=(11, 12, 14))
    return img.convert('RGB')

enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{CW}x{CH}', '-r', str(FPS), '-i', '-',
                        '-c:v', 'libx264', '-crf', '23', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', OUT],
                       stdin=subprocess.PIPE)
n = 0
for t in ts:
    enc.stdin.write(frame(t).tobytes()); n += 1
if cfg.get('replay'):
  ra, rb = cfg['replay']; sp = cfg['replay_speed']
  for t in np.arange(ra, rb, sp / FPS):
    enc.stdin.write(frame(t, replay=cfg.get('replay_label', f'{sp:g}× replay of the pulse')).tobytes()); n += 1
last = frame(t1)
for _ in range(FPS): enc.stdin.write(last.tobytes()); n += 1
enc.stdin.close(); enc.wait()
frame(cfg.get('still_t', 7.2)).save(OUT.rsplit('.', 1)[0] + '_still.png')
frame(1.0).save(OUT.rsplit('.', 1)[0] + '_still0.png')
frame(cfg.get('poster_t', 9.5)).save(OUT.rsplit('.', 1)[0] + '_poster.jpg', quality=88)
print('frames', n, 'size', CW, CH)
