"""Cache reuse and two actual stale-evidence risks; no asset mutation or UE launch."""
import ast
import contextlib
import importlib.util
import io
import json
from pathlib import Path
from unittest.mock import patch

T = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('baseline556', T / 'baseline.py')
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
summary = b.read(b.E / 'result.json')
original_sha = b.sha

for p in T.glob('*.py'): ast.parse(p.read_bytes())
with patch('subprocess.Popen', side_effect=AssertionError('Unexpected native relaunch')):
    with contextlib.redirect_stdout(io.StringIO()) as out: b.main()
    assert 'Reused exact read-only native baseline' in out.getvalue()

    def rejected(target, expected):
        def changed_sha(p): return '0' * 64 if Path(p) == target else original_sha(p)
        with patch.object(b, 'sha', changed_sha):
            try: b.main()
            except AssertionError as error:
                assert expected in str(error), str(error)
                return
        raise AssertionError('Stale baseline incorrectly accepted')

    rejected(b.L / next(iter(summary['dependencies'])), 'Baseline asset changed')
    rejected(b.E / 'baseline.json', '')

baseline = b.read(b.E / 'baseline.json')
assert len(baseline['parts']) == 20 and len({p['id'] for p in baseline['parts']}) == 20
assert all(p['uvChannels'] == 2 and not any(p['collision']['simple'].values()) for p in baseline['parts'])
assert b.read(b.E / 'read-safety.json')['exitCode'] == 0
assert b.read(b.E / 'protection.json')['productionUnchanged']
report = dict(task='MAIN556', passed=True, nativeBaseline=str(b.E / 'baseline.json'),
              tests=['exact current evidence reused without Unreal', 'changed original asset rejected', 'changed evidence rejected'],
              assets=20, totalOriginalTriangles=sum(p['triangles'] for p in baseline['parts']),
              gameRebuildRequired=False, reason='Only standalone Python reads of existing assets; no runtime source or asset edits.',
              candidateValidated=False, gpuVerified=False, newScreenshots=0)
b.write(b.E.parent / 'baseline-check.json', report)
print(json.dumps(report, ensure_ascii=False))
