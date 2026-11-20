# Stream fall sample (Claude), native read along the fall arc: luminance sampled on the projected trajectory centreline (0.25 px steps, bilinear)
# in every decoded frame; time-mean removed (the static part); per arc segment the frame-to-frame 1D shift that best matches the modulation
# (positive = downstream, lip -> bin). Also the kymograph modulation amplitude per segment.
# Usage: python b2_arc_read.py <fall.json> <frames dir or mp4> <frames> <out json>
import sys, json, subprocess, os
import numpy as np
sys.dont_write_bytecode = True
FJ, SRC, NFR, OUT = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
FF = r'C:\Users\A\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.1-full_build\bin\ffmpeg.exe'
R = json.load(open(FJ)); vis = [v for v in R['trajectory']['centreVisibility'] if v['blockedBy'] in (None, 'lip')]
pts = np.array([v['px'] for v in vis]); taus = np.array([v['tau'] for v in vis])
seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; L = seg[-1]; s = np.arange(0, L, 0.25)
xy = np.c_[np.interp(s, seg, pts[:, 0]), np.interp(s, seg, pts[:, 1])]; tau_s = np.interp(s, seg, taus)
def frames():
    if SRC.endswith('.mp4'):
        raw = subprocess.run([FF, '-v', 'error', '-i', SRC, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
        a = np.frombuffer(raw, np.uint8).reshape(-1, 720, 1280, 3); return a[-NFR:]
    out = []
    for k in range(NFR):
        raw = subprocess.run([FF, '-v', 'error', '-i', os.path.join(SRC, 'f%04d.png' % k), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
        out.append(np.frombuffer(raw, np.uint8).reshape(720, 1280, 3))
    return np.array(out)
FR = frames().astype(float) @ np.array([0.2126, 0.7152, 0.0722])
def samp(im):
    x = xy[:, 0] - 0.5; y = xy[:, 1] - 0.5; x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = x - x0; fy = y - y0
    return im[y0, x0] * (1 - fx) * (1 - fy) + im[y0, x0 + 1] * fx * (1 - fy) + im[y0 + 1, x0] * (1 - fx) * fy + im[y0 + 1, x0 + 1] * fx * fy
K = np.array([samp(im) for im in FR]); M = K - K.mean(0)
segs = {'upper (wall, tau 0-0.3)': (tau_s < 0.3), 'middle (tau 0.3-0.6)': (tau_s >= 0.3) & (tau_s < 0.6), 'lower (bin back wall, tau 0.6-0.82)': (tau_s >= 0.6)}
sh = np.arange(-12, 13)  # in 0.25 px steps = -3..+3 px
rep = {'arcLengthPx': round(float(L), 2), 'samples': int(len(s)), 'segments': {}}
for name, m in segs.items():
    idx = np.flatnonzero(m); best = []
    for k in range(NFR):
        a, b = M[k], M[(k + 1) % NFR]; errs = []
        for d in sh:
            j = idx - d; ok = (j >= 0) & (j < len(s)); errs.append(np.mean(np.abs(b[idx[ok]] - a[j[ok]])) if ok.sum() > 4 else 1e9)
        best.append(float(sh[int(np.argmin(errs))] * 0.25))
    best = np.array(best); exp_ = np.diff(np.interp(np.array([0.0, 1 / 30]) + tau_s[idx].mean(), tau_s, s))[0]
    rep['segments'][name] = {'modulationStd': round(float(M[:, idx].std()), 2), 'modulationP90Abs': round(float(np.percentile(np.abs(M[:, idx]), 90)), 2),
                             'shiftPxMedian': float(np.median(best)), 'downstreamFrac': round(float((best > 0).mean()), 3), 'upstreamFrac': round(float((best < 0).mean()), 3),
                             'zeroFrac': round(float((best == 0).mean()), 3), 'expectedPxPerFrame': round(float(exp_), 3), 'arcPx': [round(float(s[idx[0]]), 2), round(float(s[idx[-1]]), 2)],
                             'screenPx': [xy[idx[0]].round(1).tolist(), xy[idx[-1]].round(1).tolist()]}
json.dump(rep, open(OUT, 'w'), indent=1); print('ARC_OK', json.dumps(rep))
