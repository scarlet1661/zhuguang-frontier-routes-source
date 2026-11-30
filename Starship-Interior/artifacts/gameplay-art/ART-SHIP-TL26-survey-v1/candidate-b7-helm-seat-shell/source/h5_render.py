# TL26 helm seat study (Claude): render the study shots, one Blender job after the other. Usage: python h5_render.py <samples> <tag>=<pieces.npz>=<shots.json> [...]
import sys, os, subprocess, time
H = os.path.dirname(os.path.abspath(__file__)); samples = sys.argv[1]
for a in sys.argv[2:]:
    tag, npz, shots = a.split('=', 2); w = os.path.join(H, 'h', tag); os.makedirs(w, exist_ok=True); t0 = time.time()
    r = subprocess.run([sys.executable, '-B', os.path.join(H, 'runjob_o1.py'), 'h_%s_%s' % (tag, os.path.basename(shots)[:-5]), npz, w, tag, 'render:%s' % samples, shots], capture_output=True, text=True, encoding='utf-8', errors='replace')
    print('==== %s %s  %.0f s  exit %d' % (tag, os.path.basename(shots), time.time() - t0, r.returncode), flush=True); print('\n'.join(l for l in r.stdout.splitlines() if 'B5_' in l or 'Error' in l or 'Traceback' in l)[-1200:], r.stderr[-600:], flush=True)
