#!/usr/bin/env python
"""Average N side-camera frames at a fixed exposure/gain and save avg .npy + .png (raw mean) + stats.

    python spot_capture.py TAG [-e MS] [-g GAIN] [-n N] [--roi x,y,w,h]
Writes side_camera/spot/<gps>_<TAG>_e<ms>_g<gain>_n<N>.{npy,png}. Used for laser-on / laser-blocked /
backlit-silhouette triples taken from one camera position (camera_utils/side_camera/HANDOFF.md).
"""
import argparse, os, sys, time
import numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from side_cam import SideCam, gps_now, stats

ap = argparse.ArgumentParser()
ap.add_argument('tag'); ap.add_argument('-e', '--exposure', type=float, default=30); ap.add_argument('-g', '--gain', type=int, default=0)
ap.add_argument('-n', type=int, default=20); ap.add_argument('--roi', default='363,255,241,194', help='box for the printed stats only')
ap.add_argument('-o', '--outdir', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'spot'))
a = ap.parse_args()
os.makedirs(a.outdir, exist_ok=True)
cam = SideCam(); cam.set_pixel_clock(24); cam.set_fps(10)
exp = cam.set_exposure_ms(a.exposure); gain = cam.set_gain(a.gain)
for _ in range(3): cam.grab()
t0 = time.time(); F = np.array([cam.grab() for _ in range(a.n)], dtype=np.float32); cam.close()
avg = F.mean(0); x, y, w, h = map(int, a.roi.split(',')); b = avg[y:y+h, x:x+w]
base = os.path.join(a.outdir, f"side_gps{gps_now()}_{a.tag}_e{exp:g}ms_g{gain}_n{a.n}")
np.save(base + '.npy', avg); cv2.imwrite(base + '.png', np.clip(avg, 0, 255).astype(np.uint8))
print(f"saved {base}.npy/.png  ({a.n} frames in {time.time()-t0:.1f} s, exposure {exp:.3f} ms, gain {gain})")
print(f"  full frame: {stats(np.clip(avg,0,255).astype(np.uint8))}")
print(f"  box {a.roi}: median {np.median(b):.1f} p99 {np.percentile(b,99):.1f} max {b.max():.1f} at full-frame ({x+b.argmax()%w}, {y+b.argmax()//w}); "
      f"single-frame max in box {F[:, y:y+h, x:x+w].max():.0f}")
