# TL26-BATCH-05 option study (Claude): render the given shots file for the given build tags, one Blender job after the other. Usage: python o1_render_all.py <shots.json> <samples> <log suffix> <tag> [<tag> ...]
import sys, os, subprocess, time
H = os.path.dirname(os.path.abspath(__file__)); shots, samples, suf = sys.argv[1:4]
for tag in sys.argv[4:]:
    w = os.path.join(H, 'o', tag); t0 = time.time()
    r = subprocess.run([sys.executable, '-B', os.path.join(H, 'runjob_o1.py'), '%s_%s' % (tag, suf), os.path.join(w, 'data', 'pieces.npz'), w, tag, 'render:%s' % samples, shots], capture_output=True, text=True, encoding='utf-8', errors='replace')
    print('==== %s  %.0f s  exit %d' % (tag, time.time() - t0, r.returncode), flush=True); print('\n'.join(l for l in r.stdout.splitlines() if 'B5_' in l or 'Error' in l or 'Traceback' in l)[-1500:], r.stderr[-600:], flush=True)
