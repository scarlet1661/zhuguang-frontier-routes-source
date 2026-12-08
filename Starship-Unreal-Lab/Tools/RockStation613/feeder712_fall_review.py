"""Shipping review of the Feeder711 intermittent fall: same camera / exposure reference (MAIN712 continuous stream) vs four-slot candidate frames.
Answers, on the original frame: (1) does a visible gap under the discharge lip last several consecutive frames; (2) is the same ore batch
recognisable later above the bin mouth. A still rock patch next to the stream is the jitter / exposure control. Reports missing sample phases.
Reuses the stream_gaps projection (check_views.xyz / ue_basis, capture camera from phase-108.json) and the lip -> bin ballistic path of
motion-stream-fall-p0 (unreal-stream-fall.json); release timing from batch/timing.json.
Usage (from Starship-Unreal-Lab):
  python Tools/RockStation613/feeder712_fall_review.py --reference <capture dir> --candidate <capture dir> --out <dir> [--pattern rotor-*.png]
A capture dir holds the PNGs and phase-108.json (presentationMetrics.samples: file, rotorSeconds, siteCameraCm, rotation, fov, siteRoot, exposure)."""
import argparse, fnmatch, json, math, os, re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

LAB = Path(os.environ.get('WF711_LAB') or Path(__file__).resolve().parents[2])
sys.path.insert(0, str(LAB / 'Tools/Foundation574'))
from check_views import xyz, ue_basis
FAMILY = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1'
LUMA = np.array([.2126, .7152, .0722])
UPPER, LOWER = (0.0, 0.30), (0.60, 0.82)         # tau windows: under the lip / above the bin mouth (hidden by the near rim at 0.84 s)


def capture(folder, pattern):
    folder = Path(folder); samples = json.loads((folder / 'phase-108.json').read_bytes())['presentationMetrics']['samples']
    def timestamp(s): return s.get('streamSimSeconds', s.get('rotorSeconds'))
    rows = sorted((s for s in samples if fnmatch.fnmatch(s['file'], pattern)), key=lambda s: timestamp(s) or 0.0)
    assert rows, 'no %s samples in %s' % (pattern, folder)
    frames = [dict(file=str((folder / s['file']).resolve()), t=timestamp(s), camera=(s['siteCameraCm'], s['rotation'], s['fov'], s.get('siteRoot', '')),
                   exposure=json.dumps(s.get('exposure'), sort_keys=True)) for s in rows]
    size = Image.open(frames[0]['file']).size
    return frames, size


def projector(frame, size):
    cam, rot, fov, root = frame['camera']; w, h = size
    eye = xyz(cam) / 100; axes = ue_basis(xyz(rot)) @ (ue_basis(xyz(root.split('|')[1])).T if '|' in root else np.eye(3))
    f = w / 2 / math.tan(math.radians(fov / 2))
    def px(p):
        c = (np.atleast_2d(p) - eye) @ axes.T; return np.array([w / 2, h / 2]) + f * c[:, 1:] * [1, -1] / c[:, :1]
    return px


def luma(path): return np.asarray(Image.open(path).convert('RGB')).astype(float) @ LUMA


def bilinear(img, pts):
    x, y = pts[:, 0] - .5, pts[:, 1] - .5; x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - x0, y - y0
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)


def runs(flags, times, step):
    # consecutive flagged frames; a sampling hole longer than 1.5 steps breaks a run
    out, cur = [], []
    for k, (f, t) in enumerate(zip(flags, times)):
        if f and cur and t - times[cur[-1]] <= 1.5 * step:
            cur.append(k); continue
        if cur: out.append(cur)
        cur = [k] if f else []
    if cur: out.append(cur)
    return [dict(frames=len(r), start=round(times[r[0]], 4), end=round(times[r[-1]], 4)) for r in out]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--reference', required=True); ap.add_argument('--candidate', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--pattern', default='rotor-*.png'); ap.add_argument('--ref-pattern', default=None, help='reference frames, e.g. berth-wide.png for a single MAIN712 frame'); ap.add_argument('--trajectory', default=str(FAMILY / 'motion-stream-fall-p0/data/unreal-stream-fall.json'))
    ap.add_argument('--timing', default=str(LAB / 'Automation/Evidence/Feeder711/uv/splash/batch/timing.json')); ap.add_argument('--phase-offset', type=float, default=0.0)
    ap.add_argument('--source-note', default=''); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    ref, rsize = capture(a.reference, a.ref_pattern or a.pattern); cand, csize = capture(a.candidate, a.pattern)
    ref = [dict(f, t=f['t'] if f['t'] is not None else 0.0) for f in ref]
    same = dict(resolution=rsize == csize, camera=len({f['camera'] for f in ref + cand}) == 1, exposure=len({f['exposure'] for f in ref + cand}) == 1)
    if not all(same.values()): raise SystemExit('reference and candidate differ: %s' % same)
    w, h = csize; scale = h / 720.0; px = projector(cand[0], csize)
    # ---- lip -> bin path (stream_gaps convention) and probes every 0.01 s with a +-1 px band across the path
    tr = json.loads(Path(a.trajectory).read_bytes())['trajectory']
    lip = np.array(tr['lipUeCm']) / 100; vel = np.array(tr['dirUnit']) * tr['v0CmPerSec'] / 100; g = np.array([0, 0, -tr['gravityCmPerSec2'] / 100])
    tau = np.round(np.arange(0, 0.8201, 0.01), 4); P = px(lip + tau[:, None] * vel + .5 * tau[:, None] ** 2 * g)
    tang = np.gradient(P, axis=0); tang /= np.linalg.norm(tang, axis=1)[:, None]; nrm = np.c_[-tang[:, 1], tang[:, 0]]
    band = np.concatenate([P + k * nrm for k in (-1, 0, 1)])
    def profile(img): return bilinear(img, band).reshape(3, -1).mean(0)
    rock = np.round(P[0] + np.array([23, -32]) * scale).astype(int); rs = int(round(24 * scale)); RX, RY = rock[0], rock[1]
    def patch(img): return img[RY:RY + rs, RX:RX + rs]
    R = np.array([profile(luma(f['file'])) for f in ref]); rp = [patch(luma(f['file'])) for f in ref]; Rmed = np.median(R, 0); Rsig = R.std(0)
    rockRef = np.median(np.stack(rp), 0)
    thr = np.maximum(4.0, 3 * Rsig)
    C = []; jit = []
    for f in cand:
        img = luma(f['file']); C.append(profile(img)); pc = patch(img)
        best = min(((float(np.abs(np.roll(np.roll(pc, dy, 0), dx, 1)[3:-3, 3:-3] - rockRef[3:-3, 3:-3]).mean()), dy, dx) for dy in range(-3, 4) for dx in range(-3, 4)))
        jit.append(dict(t=round(f['t'], 4), shiftPx=[best[2], best[1]], rockMeanDelta=round(float(pc.mean() - rockRef.mean()), 2)))
    C = np.array(C); gap = np.abs(C - Rmed) > thr; times = np.array([f['t'] for f in cand])
    up = (tau >= UPPER[0]) & (tau <= UPPER[1]); lo = (tau >= LOWER[0]) & (tau <= LOWER[1])
    gu = gap[:, up].mean(1); gl = gap[:, lo].mean(1)
    dts = np.diff(times); step = float(np.median(dts)) if len(dts) else 0.0
    # ---- same batch: presence by release time t0 = t - tau, from the upper and from the lower window
    def by_release(mask):
        t0 = (times[:, None] - tau[None, mask]).ravel(); ore = (~gap[:, mask]).ravel().astype(float); b = np.round(t0 * 30).astype(int)
        return {k: float(ore[b == k].mean()) for k in np.unique(b)}
    pu, pl = by_release(up), by_release(lo); both = sorted(set(pu) & set(pl))
    follow = dict(sharedReleaseBins=len(both))
    if both:
        u = np.array([pu[k] for k in both]); l = np.array([pl[k] for k in both]); gapBins = u < .5
        follow.update(agreement=round(float(((u >= .5) == (l >= .5)).mean()), 3), gapBinsUnderLip=int(gapBins.sum()),
                      gapsSeenAboveBin=int((gapBins & (l < .5)).sum()), lowerGapContrastMedian=round(float(np.median(np.abs(C - Rmed)[:, lo][gap[:, lo]])), 2) if gap[:, lo].any() else 0.0)
    # ---- sampling: 1/30 s steps; span >= longest release interval (+1 frame) for the lip question, + lag to the bin for the batch question
    tm = json.loads(Path(a.timing).read_bytes()); rel = np.array(tm['releaseFrames30']) / 30.0; per = tm['periodFrames30'] / 30.0
    maxInterval = float(np.max(np.diff(np.r_[rel, rel[0] + per]))); needLip = maxInterval + 1 / 30; needBatch = maxInterval + LOWER[1] + 1 / 30
    grid = times[0] + np.arange(int(round(needBatch * 30)) + 1) / 30.0
    have = lambda t: np.any(np.abs(times - t) < 0.25 / 30)
    missing = [round(float(t), 4) for t in grid if not have(t)]
    m = re.match(r'(.*?)(\d+)(\.png)$', Path(cand[-1]['file']).name)
    missingNames = ['%s%0*d%s' % (m.group(1), len(m.group(2)), int(m.group(2)) + int(round((t - times[-1]) * 30)), m.group(3)) for t in missing if t > times[-1]] if m and abs(step - 1 / 30) < 1e-3 else []
    phases = sorted({round(float((t - a.phase_offset) % per), 4) for t in missing})
    sampling = dict(frames=len(cand), stepSec=round(step, 5), spanSec=round(float(times[-1] - times[0]), 4), uniform30Hz=bool(len(dts) and np.allclose(dts, 1 / 30, atol=1e-3)),
                    needSpanLipSec=round(needLip, 4), needSpanBatchSec=round(needBatch, 4), longestReleaseIntervalSec=round(maxInterval, 4),
                    enoughForLipGap=bool(times[-1] - times[0] >= needLip - 1e-6 and step <= 1 / 30 + 1e-3), enoughForBatch=bool(not missing),
                    missingTimes=missing, missingFrames=missingNames, missingReleasePhasesSec=phases, phaseNote='stream simulation time when recorded; legacy rotor time otherwise, minus phase-offset (mod %.4g s)' % per)
    lipRuns = runs(gu >= .5, times, 1 / 30)
    jitterFree = all(j['shiftPx'] == [0, 0] for j in jit) and all(abs(j['rockMeanDelta']) <= 2.0 for j in jit)
    report = dict(source=a.source_note, reference=dict(dir=str(Path(a.reference).resolve()), frames=len(ref)), candidate=dict(dir=str(Path(a.candidate).resolve()), frames=len(cand)),
                  resolution=list(csize), sameCameraExposureResolution=same, lipPx=P[0].round(1).tolist(), binAbovePx=P[lo][-1].round(1).tolist(), rockPatch=[int(RX), int(RY), rs, rs],
                  threshold='|candidate - reference median| > max(4, 3 x reference temporal std) grey levels, per probe',
                  lipGap=dict(perFrameGapFraction=[round(float(x), 3) for x in gu], runs=lipRuns, longestRunFrames=max([r['frames'] for r in lipRuns], default=0)),
                  aboveBin=dict(perFrameGapFraction=[round(float(x), 3) for x in gl]), sameBatch=follow, jitterControl=dict(free=jitterFree, frames=jit),
                  sampling=sampling, fullFrames=[f['file'] for f in cand], referenceFrames=[f['file'] for f in ref],
                  verdict='not judged here: run on the same-build Shipping capture' if a.source_note else 'see lipGap / sameBatch / jitterControl / sampling')
    (out / 'review.json').write_text(json.dumps(report, indent=1, ensure_ascii=False), 'utf8')
    (out / 'full-frames.txt').write_text('\n'.join('%.4f  %s' % (f['t'], f['file']) for f in cand) + '\n', 'utf8')
    # ---- native-size continuous crops with times (crops untouched; labels outside)
    lo_x = int(math.floor(min(P[:, 0].min(), RX) - 8 * scale)); hi_x = int(math.ceil(max(P[:, 0].max(), RX + rs) + 8 * scale))
    lo_y = int(math.floor(min(P[:, 1].min(), RY) - 8 * scale)); hi_y = int(math.ceil(max(P[:, 1].max(), RY + rs) + 8 * scale))
    cw, ch = hi_x - lo_x, hi_y - lo_y; cols = 8; lab_h = 14; pad = 4; nrows = math.ceil(len(cand) / cols)
    top = 30; sheet = Image.new('RGB', (pad + cols * (cw + pad), top + nrows * (ch + lab_h + pad)), (24, 28, 32)); d = ImageDraw.Draw(sheet)
    d.text((pad, 3), 'native crops x=%d..%d y=%d..%d of %dx%d, t in seconds' % (lo_x, hi_x, lo_y, hi_y, w, h), fill=(220, 220, 220))
    d.text((pad, 15), (a.source_note or 'same-build Shipping capture')[:86], fill=(200, 200, 150))
    for k, f in enumerate(cand):
        r, c = divmod(k, cols); x = pad + c * (cw + pad); y = top + r * (ch + lab_h + pad)
        sheet.paste(Image.open(f['file']).convert('RGB').crop((lo_x, lo_y, hi_x, hi_y)), (x, y)); d.text((x, y + ch + 1), 't=%.3f' % f['t'], fill=(235, 235, 235))
    sheet.save(out / 'crops-native.png')
    print('REVIEW', json.dumps(dict(lipLongestRun=report['lipGap']['longestRunFrames'], sameBatch=follow, jitterFree=jitterFree, sampling={k: sampling[k] for k in ('frames', 'spanSec', 'enoughForLipGap', 'enoughForBatch', 'missingFrames')})))


if __name__ == '__main__':
    main()
