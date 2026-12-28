"""Track the red pendulum rod in a front-view QUBE-Servo video.
Usage: python3 track.py video.mp4 out.json
Writes per-frame (30 fps) rod centroid/direction/length in 540x960 coordinates,
and the detected experiment start (first motion of swing-up)."""
import sys, json, subprocess, numpy as np, cv2
W, H = 540, 960
src, out = sys.argv[1], sys.argv[2]
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-vf', f'fps=30,scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
rows = []
while True:
    b = p.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    fr = np.frombuffer(b, np.uint8).reshape(H, W, 3)
    hsv = cv2.cvtColor(fr, cv2.COLOR_RGB2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    m = (((h < 8) | (h > 165)) & (s > 90) & (v > 70)).astype(np.uint8)
    m[860:] = 0                      # red trim of the base
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    best = None
    for j in range(1, n):
        if st[j, 4] < 300: continue
        ys, xs = np.nonzero(lab == j)
        pts = np.stack([xs, ys], 1).astype(float); c = pts.mean(0)
        ev, evec = np.linalg.eigh(np.cov((pts - c).T))
        if ev[1] / max(ev[0], 1e-6) < 16: continue          # not rod-like
        L = 4 * np.sqrt(ev[1])
        if best is None or L > best['L']:
            d = evec[:, 1]
            if d[1] > 0: d = -d                               # point upward
            pr = (pts - c) @ d; lo, hi = np.percentile(pr, 1), np.percentile(pr, 99)
            best = dict(cx=float(c[0]), cy=float(c[1]), dx=float(d[0]), dy=float(d[1]), L=float(L),
                        bx=float(c[0] + d[0] * lo), by=float(c[1] + d[1] * lo), tx=float(c[0] + d[0] * hi), ty=float(c[1] + d[1] * hi))
    rows.append(best)
x0 = next(r for r in rows if r)
start = None
for k, r in enumerate(rows):
    if r and (abs(r['cx'] - x0['cx']) > 6 or abs(r['cy'] - x0['cy']) > 6):
        start = k / 30; break
json.dump(dict(fps=30, start=start, rows=rows), open(out, 'w'))
print(src, 'frames', len(rows), 'start', start)
