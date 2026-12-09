# compact view of data/check.json and of the per-frame measures
import sys, os, json
import numpy as np
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); c = json.load(open(os.path.join(B, 'data', 'check.json'), encoding='utf-8'))
print('fastest', c['entryAndExit']['fastestCmPerS'], 'entry', c['entryAndExit']['frame0EqualsParentHoldFrame'], c['entryAndExit']['lastFrameEqualsParentHoldFrame'])
for k in c['contacts']: print(' ', k['hand'], k['placement'], k['half'], k['frames'], k['gapToPartCm(min, max)'], k['mittenSamplesWithin0.15Cm(min)'], k['mittenRegions'])
print('mitten x', [(k['hand'], k['piece'], k['deepestCm'], k['at'][:8], k['frames']) for k in c['mittenCrossings(deeper than 0.02 cm)']])
print('body x', [(k['bodyPart'], k['piece'], k['deepestCm'], k['first'], k['last'], k['frames']) for k in c['bodyCrossings(deeper than 0.15 cm, arms, trunk, legs)']])
print('beyond', c['beyondLimits'])
print('hands apart', c['handsApartMinCm'], c['handsApartAtFrame'], 'bar', c['trunkOverThePushBar']['minGapCm'], 'balance', c['balance']['marginInsideTheSolesCm(min while working)'], c['balance']['atFrame'], 'feet', c['feet']['bothFeetPlantedFrames'], 'eye', c['eye'].get('distanceCm(min, max, frames 62..376)'))
Z = np.load(os.path.join(B, 'work', 'perf_fix.npz')); M = json.loads(str(Z['meas']))
lim = {'ext': (-75, 70), 'side': (-20, 35), 'pron': (-90, 85)}
for k in 'lr':
    for x in lim:
        v = np.array([m['arm_' + k][x] for m in M]); bad = np.flatnonzero((v < lim[x][0]) | (v > lim[x][1]))
        if len(bad):
            runs = []; a = bad[0]; b = a
            for i in bad[1:]:
                if i == b + 1: b = i
                else: runs.append((int(a), int(b), round(float(v[a:b + 1][np.argmax(np.abs(v[a:b + 1]))]), 1))); a = b = i
            runs.append((int(a), int(b), round(float(v[a:b + 1][np.argmax(np.abs(v[a:b + 1]))]), 1))); print(' over', k, x, runs)
if len(sys.argv) > 1:
    a, b = int(sys.argv[1]), int(sys.argv[2])
    for p in range(a, b + 1, int(sys.argv[3]) if len(sys.argv) > 3 else 2): print(p, {k: [round(M[p]['arm_' + k][x], 1) for x in ('ext', 'side', 'pron', 'elbow', 'reach')] for k in 'lr'})
