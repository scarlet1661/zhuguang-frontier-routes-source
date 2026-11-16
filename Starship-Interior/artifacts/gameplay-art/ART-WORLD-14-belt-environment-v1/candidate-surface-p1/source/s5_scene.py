# ART-WORLD-14 candidate-surface-p1 (Claude, MAIN577): runs the frozen ART-WORLD-11 source-main-p0/m1_scene.py unchanged except for WHERE it reads the
# 105-row World428 assembly. MAIN576 appended the foundation574 row to Content/World428/Data/assembly.json, so the frozen script's SHA guard (MAIN563
# fd592dfd...) now fails on the live file; Foundation574/production-before/assembly.json is that exact file (same SHA, the guard still runs). The
# mother rock itself is drawn by s5_render.py, so the scene (installed rows + pad / ship boxes) is identical to the MAIN574 one.
# Usage: python s5_scene.py <m1 work dir> <out dir>
import sys, os, runpy
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..'))
SRC = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-11-belt-mine-worksite-v1', 'source-main-p0', 'm1_scene.py')
OLD = os.path.join(GAME, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Foundation574', 'production-before', 'assembly.json')
code = open(SRC, encoding='utf-8').read(); key = "ASMP = CT['currentAssembly']['path']"; assert code.count(key) == 1, 'frozen m1_scene changed'
code = code.replace(key, 'ASMP = ' + repr(OLD)); sys.dont_write_bytecode = True; sys.argv = [SRC] + sys.argv[1:3]
exec(compile(code, SRC, 'exec'), {'__file__': SRC, '__name__': '__main__'})
