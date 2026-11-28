# TL26 vestibule, port side version A (Claude): the two Blender jobs of the package, one after the other: the package views (preview lights) and the two frames under the light fitted to the client capture.
# Usage: python s8_render.py <work dir> <package shots json> <fit shots json>
import sys, os, subprocess, time
H = os.path.dirname(os.path.abspath(__file__)); W, SH, FS = sys.argv[1:4]; npz = os.path.join(W, 'data', 'pieces.npz')
for script, log, out, tag, mode, shots in (('runjob5.py', 'rP', W, 'cand', 'render:64', SH), ('runjob_o1.py', 'v_P', os.path.join(H, 'v', 'P'), 'P', 'render:96', FS)):
    t0 = time.time(); r = subprocess.run([sys.executable, '-B', os.path.join(H, script), log, npz, out, tag, mode, shots], capture_output=True, text=True, encoding='utf-8', errors='replace')
    print('==== %s %s  %.0f s  exit %d' % (script, tag, time.time() - t0, r.returncode), flush=True); print('\n'.join(l for l in r.stdout.splitlines() if 'B5_' in l or 'Error' in l or 'Traceback' in l)[-2500:], r.stderr[-600:], flush=True)
