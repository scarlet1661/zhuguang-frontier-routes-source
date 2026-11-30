# TL26 helm swivel seat, version A (Claude): the Blender jobs of the package, one after the other: base and candidate views under the preview lights, then the walk-in frame under the light fitted to the capture.
# Usage: python s10_render.py <work dir> <base pieces.npz> <package shots json> <fit shots json>
import sys, os, subprocess, time
H = os.path.dirname(os.path.abspath(__file__)); W, BASE, SH, FS = sys.argv[1:5]
for script, log, npz, out, tag, mode, shots in (('runjob5.py', 'rHb', BASE, W, 'base', 'render:64', SH), ('runjob5.py', 'rHc', os.path.join(W, 'data', 'pieces.npz'), W, 'cand', 'render:64', SH),
                                                ('runjob_o1.py', 'h_F', os.path.join(W, 'data', 'pieces.npz'), os.path.join(H, 'h', 'F'), 'F', 'render:96', FS)):
    t0 = time.time(); r = subprocess.run([sys.executable, '-B', os.path.join(H, script), log, npz, out, tag, mode, shots], capture_output=True, text=True, encoding='utf-8', errors='replace')
    print('==== %s %s  %.0f s  exit %d' % (script, tag, time.time() - t0, r.returncode), flush=True); print('\n'.join(l for l in r.stdout.splitlines() if 'B5_' in l or 'Error' in l or 'Traceback' in l)[-2500:], r.stderr[-600:], flush=True)
