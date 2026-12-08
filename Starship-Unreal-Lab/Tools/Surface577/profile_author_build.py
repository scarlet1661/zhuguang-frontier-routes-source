"""Bounded diagnosis of the still-running author build, in an owned directory.

Run only the calculation prefix before FBX output, with one BLAS thread. Never
attach to, signal, terminate or modify the author's process/source/work files.
"""
import ast
import cProfile
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
from diagnose import L, A, E, ref, sha, write

SOURCE = A / 'ART-WORLD-14-belt-environment-v1/source-surface-p1/s5_build.py'
INPUT = Path('C:/Users/A/AppData/Local/Temp/claude/d9eb69a47ed69959/ef1f76eb-c338-4706-8628-34724748c675/scratchpad/s577/w0/m1')
OUT = E / 'author-build-profile-r2'


def child():
    raw = (OUT / 'source-snapshot.py').read_text(encoding='utf-8')
    prefix = raw.split('# ------------------------------------------------------------------ FBX:')[0]
    # Print the actual refinement rung, not every line/triangle.
    prefix = prefix.replace('    r = refine(L)\n', "    print('START refine', L, flush=True)\n    r = refine(L)\n    print('END refine', L, len(r[2]), flush=True)\n")
    tree = ast.parse(prefix, filename=str(SOURCE))
    sys.argv = [str(SOURCE), str(INPUT), str(OUT / 'work')]
    context = {'__name__': '__main__', '__file__': str(SOURCE)}
    profile = cProfile.Profile()
    start = time.monotonic()
    profile.enable()
    try:
        for node in tree.body:
            print('NODE', node.lineno, type(node).__name__, round(time.monotonic() - start, 3), flush=True)
            exec(compile(ast.Module(body=[node], type_ignores=[]), str(SOURCE), 'exec'), context)
    finally:
        profile.disable()
        profile.dump_stats(OUT / 'prefix.prof')
    print('PREFIX COMPLETE', round(time.monotonic() - start, 3), flush=True)


def main():
    assert not OUT.exists(), 'Keep the previous diagnostic; do not repeat a timed-out run unchanged.'
    OUT.mkdir()
    snapshot = SOURCE.read_bytes()
    (OUT / 'source-snapshot.py').write_bytes(snapshot)
    original = dict(path=str(SOURCE), sha256=sha(OUT / 'source-snapshot.py'))
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', NUMEXPR_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1')
    start = time.monotonic()
    with (OUT / 'prefix.log').open('wb') as log:
        process = subprocess.Popen([sys.executable, '-u', '-B', str(Path(__file__)), '--child'], env=env, cwd=L,
            stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        timeout = False
        try:
            process.wait(timeout=45)
        except subprocess.TimeoutExpired:
            timeout = True
            process.kill()  # Our bounded diagnostic only; never the author's PID.
            process.wait()
    result = dict(source=original, childPid=process.pid, elapsedSeconds=time.monotonic()-start,
        timedOut=timeout, exitCode=process.returncode, stoppedOnlyOwnDiagnostic=timeout,
        snapshot=ref(OUT / 'source-snapshot.py'), currentSourceUnchanged=sha(SOURCE)==original['sha256'],
        authorProcessModified=False, authorFilesWritten=False, gpuUsed=False,
        threadLimits={k:env[k] for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS')})
    write(OUT / 'result.json', result)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    child() if '--child' in sys.argv else main()
