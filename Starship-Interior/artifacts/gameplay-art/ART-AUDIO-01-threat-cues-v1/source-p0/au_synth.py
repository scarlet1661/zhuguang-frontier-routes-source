# ART-AUDIO-01 (Claude, MAIN403): synthesise the three threat cues from au_spec.json and measure them. Writes files only - nothing is played.
# Additive sine synthesis (deterministic, no noise, no samples), raised-cosine fades, first / last sample exactly 0, sample peak normalised to the
# cue target, true peak by 4x FFT oversampling kept under the spec limit. 48 kHz / 16-bit / mono PCM WAV via the standard wave module.
# Usage: python au_synth.py <source dir> <work dir>
import sys, os, json, wave, hashlib
import numpy as np
SRC, WORK = sys.argv[1:3]
SPEC = json.load(open(os.path.join(SRC, 'au_spec.json'), encoding='utf-8')); F = SPEC['format']; SR = F['sampleRate']
def db(x): return 20 * np.log10(max(float(x), 1e-12))
def ramp(n):   # raised cosine 0 -> 1 over n samples (first value exactly 0)
    return 0.5 - 0.5 * np.cos(np.pi * np.arange(n) / max(n - 1, 1))
def attack_env(t, at, ms):
    n = t - at; a = np.clip(n / (ms / 1000.), 0, 1); return np.where(n < 0, 0., 0.5 - 0.5 * np.cos(np.pi * a))

def confirmed(c, t):
    y = np.zeros_like(t)
    for s in c['strikes']:
        n = t - s['at']; on = n >= 0; a = attack_env(t, s['at'], c['attackMs'])
        for ratio, amp, tau in c['partials']:
            y += np.where(on, s['gain'] * amp * a * np.exp(-np.clip(n, 0, None) / tau) * np.sin(2 * np.pi * s['hz'] * ratio * np.clip(n, 0, None)), 0.)
    return y
def incoming(c, t):
    y = np.zeros_like(t); L = c['pulseMs'] / 1000.
    for p in c['pulses']:
        n = t - p['at']; on = (n >= 0) & (n <= L); u = np.clip(n, 0, L)
        f = c['hz'] * (1 + c['glide'] * u / L); phase = 2 * np.pi * np.cumsum(np.where(on, f, 0.)) / SR   # glide via integrated frequency
        env = np.where(on, np.minimum(np.clip(u / (c['attackMs'] / 1000.), 0, 1), np.clip((L - u) / (c['releaseMs'] / 1000.), 0, 1)), 0.)
        env = 0.5 - 0.5 * np.cos(np.pi * env)                                                                # raised-cosine edges
        rough = 1 - c['roughDepth'] * (0.5 - 0.5 * np.cos(2 * np.pi * c['roughHz'] * u))
        tone = sum(amp * np.sin(k * phase) for k, amp in c['harmonics'])
        y += p['gain'] * env * rough * tone
    return y
def cleared(c, t):
    y = np.zeros_like(t)
    for s in c['tones']:
        n = np.clip(t - s['at'], 0, None); a = attack_env(t, s['at'], c['attackMs'])
        y += s['gain'] * a * np.exp(-n / s['decay']) * sum(amp * np.sin(2 * np.pi * s['hz'] * k * n) for k, amp in c['harmonics'])
    return y
SYN = {'threat_confirmed': confirmed, 'incoming_attack': incoming, 'threat_cleared': cleared}

def true_peak(x, k=4):
    N = len(x); X = np.fft.rfft(x, 2 * N); up = np.fft.irfft(X, 2 * N * k)[:N * k] * k; return np.abs(up).max()
def analyse(q, c, name):
    x = q.astype(np.float64) / 32768.; N = len(x); env = np.convolve(np.abs(x), np.ones(240) / 240, 'same')
    peaks = []; thr = .35 * env.max(); i = 0; minsep = int(.06 * SR)
    while i < N:   # onsets: local envelope maxima above threshold, at least 60 ms apart
        if env[i] >= thr and env[i] == env[max(0, i - minsep):i + minsep].max(): peaks.append(i); i += minsep
        else: i += 1
    spec = np.abs(np.fft.rfft(x)); fr = np.fft.rfftfreq(N, 1 / SR); cen = float((spec * fr).sum() / spec.sum())
    dom = []
    for p in peaks:
        seg = x[p:p + int(.03 * SR)] * np.hanning(min(int(.03 * SR), N - p)); s2 = np.abs(np.fft.rfft(seg, 1 << 15)); dom.append(round(float(np.fft.rfftfreq(1 << 15, 1 / SR)[s2.argmax()]), 1))
    d = np.diff(q.astype(np.int64)); edge = int(.001 * SR)
    return {'file': name + '.wav', 'seconds': round(N / SR, 4), 'samples': N, 'sampleRate': SR, 'bits': 16, 'channels': 1,
            'samplePeakDbfs': round(db(np.abs(x).max()), 2), 'truePeakDbtp': round(db(true_peak(x)), 2), 'rmsDbfs': round(db(np.sqrt((x ** 2).mean())), 2),
            'clippedSamples': int((np.abs(q.astype(np.int64)) >= 32767).sum()), 'dcOffset': round(float(x.mean()), 7),
            'firstSample': int(q[0]), 'lastSample': int(q[-1]), 'maxStepFirstMs': int(np.abs(d[:edge]).max()), 'maxStepLastMs': int(np.abs(d[-edge:]).max()),
            'maxStepDbfs': round(db(np.abs(d).max() / 32768.), 2), 'fadeInMs': c['fadeInMs'], 'fadeOutMs': c['fadeOutMs'],
            'onsets': len(peaks), 'envelopePeakSeconds': [round(p / SR, 3) for p in peaks], 'dominantHzFromEnvelopePeaks30ms': dom, 'spectralCentroidHz': round(cen, 1)}

os.makedirs(WORK, exist_ok=True); REPORT = []
for name, c in SPEC['cues'].items():
    N = int(round(c['seconds'] * SR)); assert N / SR <= F['maximumSeconds'], name
    t = np.arange(N) / SR; y = SYN[name](c, t)
    y -= np.linspace(y[0], y[-1], N)                                 # remove any end offset before the fades
    fi, fo = int(c['fadeInMs'] * SR / 1000), int(c['fadeOutMs'] * SR / 1000); y[:fi] *= ramp(fi); y[-fo:] *= ramp(fo)[::-1]; y[0] = y[-1] = 0.
    g = 10 ** (c['targetPeakDbfs'] / 20) / np.abs(y).max(); y *= g
    tp = true_peak(y)
    if db(tp) > SPEC['truePeakMaxDbtp']: y *= 10 ** ((SPEC['truePeakMaxDbtp'] - db(tp)) / 20)
    q = np.round(y * 32767).astype(np.int16); q[0] = q[-1] = 0
    path = os.path.join(WORK, name + '.wav')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(q.astype('<i2').tobytes())
    with wave.open(path, 'rb') as r:                                   # read back: format and samples
        assert (r.getnchannels(), r.getsampwidth(), r.getframerate(), r.getnframes()) == (1, 2, SR, N)
        back = np.frombuffer(r.readframes(N), '<i2'); assert np.array_equal(back, q)
    a = analyse(q, c, name); a['sha256'] = hashlib.sha256(open(path, 'rb').read()).hexdigest(); a['bytes'] = os.path.getsize(path)
    a['meaning'], a['contour'], a['timbre'] = c['meaning'], c['contour'], c['timbre']
    a['pass'] = {k: bool(v) for k, v in {'durationMax': a['seconds'] <= F['maximumSeconds'], 'format': True, 'peak': a['samplePeakDbfs'] <= F['peakDbfsMax'],
                 'truePeak': a['truePeakDbtp'] <= F['peakDbfsMax'], 'noClipping': a['clippedSamples'] == 0, 'edgesZero': a['firstSample'] == 0 and a['lastSample'] == 0,
                 'noLoopChunk': True}.items()}
    REPORT.append(a)
names = [a['file'] for a in REPORT]
dist = {'onsets': {a['file']: a['onsets'] for a in REPORT}, 'centroidHz': {a['file']: a['spectralCentroidHz'] for a in REPORT},
        'contour': {a['file']: a['contour'] for a in REPORT}, 'note': 'technical separation only (onset count, pitch direction, brightness, length); listening is still pending'}
allpass = all(all(a['pass'].values()) for a in REPORT)
json.dump({'id': 'ART-AUDIO-01 technical report', 'format': F, 'truePeakMaxDbtp': SPEC['truePeakMaxDbtp'], 'cues': REPORT, 'distinguish': dist, 'allPass': allpass,
           'listening': 'pending - not listened by the author; no playback during generation'}, open(os.path.join(WORK, 'report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump(dict(SPEC['events'], format=F, files=names), open(os.path.join(WORK, 'events.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for a in REPORT:
    print('AU', a['file'], a['seconds'], 's peak', a['samplePeakDbfs'], 'tp', a['truePeakDbtp'], 'rms', a['rmsDbfs'], 'clip', a['clippedSamples'], 'edges', a['firstSample'], a['lastSample'],
          'onsets', a['onsets'], a['dominantHzFromEnvelopePeaks30ms'], 'centroid', a['spectralCentroidHz'], 'pass', all(a['pass'].values()))
print('AU allPass', allpass)
