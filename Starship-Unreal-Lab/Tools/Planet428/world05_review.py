"""Read-only WORLD05 package and combined exterior/interior geometry review."""
import contextlib
import hashlib
import io
import json
import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
PACK = ROOT / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-05-station-interior-v1/staging-p0'
OUT = LAB / 'Automation/Evidence/Planet428/world05'
EXPECTED = '1e029ea2ebd4550ec2e6144f142fb06fdc412b70405bf59461275e1deff276c0'


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify():
    assert digest(PACK / 'SHA256SUMS.txt') == EXPECTED
    rows = {}
    for line in (PACK / 'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        h, rel = line.split(None, 1)
        p = PACK / rel.strip().lstrip('*')
        assert p.resolve().is_relative_to(PACK.resolve()) and p.is_file()
        assert digest(p) == h, rel
        rows[rel.strip().lstrip('*')] = h
    assert set(rows) | {'SHA256SUMS.txt'} == {p.relative_to(PACK).as_posix() for p in PACK.rglob('*') if p.is_file()}
    return rows


def main():
    rows = verify()
    OUT.mkdir(exist_ok=True, parents=True)
    buf = io.StringIO()
    sys.argv = [str(PACK / 'source/w05_check.py'), str(ROOT), str(PACK), '--no-write']
    # run_path cannot recover its globals after sys.exit, so remove only that
    # final process-exit statement in memory; never rewrite the frozen source.
    code = (PACK / 'source/w05_check.py').read_text('utf-8-sig')
    code = code.replace("; sys.exit(0 if REP['passed'] == REP['total'] else 1)", '')
    scope = {'__file__': str(PACK / 'source/w05_check.py'), '__name__': '__review__'}
    with contextlib.redirect_stdout(buf):
        exec(compile(code, str(PACK / 'source/w05_check.py'), 'exec'), scope)
    report = scope['REP']
    assert report['passed'] == report['total'] == 12
    np, geo = scope['np'], scope['GE']
    # The author's clearance check considers the interior alone. Check it
    # against the actual frozen exterior as well, including the entry door.
    combined = []
    for name, lo, hi in scope['boxes']:
        hit = geo.tri_box_hits(scope['T4'], np.array(lo, float), np.array(hi, float), eps=-0.05)
        combined.append(dict(name=name, blockers=sorted(set(scope['O4'][hit].tolist()))))
    # Check the proposed solid contacts, not just their meshes. Floor contacts
    # are expected below the capsule; walls must not occupy its walking volume.
    contact_blocks = []
    for name, lo, hi in scope['boxes']:
        for box in scope['COLL']['boxes']:
            if box['kind'] == 'floor':
                continue
            overlap = np.minimum(hi, box['maxUeCm']) - np.maximum(lo, box['minUeCm'])
            if np.all(overlap > .05):
                contact_blocks.append(dict(path=name, contact=box['id'], overlapCm=overlap.tolist()))
    # The window uses a grey opaque plane. Record separately from the wall
    # opening so engineering does not assume the pane is already transparent.
    panes = [p for p in scope['ASM']['pieces'] if 'Pane' in p['piece']]
    result = dict(task='MAIN428', package=str(PACK), packageSHA256=EXPECTED,
                  files=len(rows)+1, authorChecks=report,
                  combinedShellClearance=combined, contactBlocks=contact_blocks,
                  paneSlots=[dict(piece=p['piece'], slots=p['slots']) for p in panes],
                  cpuPassed=not any(x['blockers'] for x in combined) and not contact_blocks,
                  unrealVerified=False, gpuVerified=False, installed=False,
                  limitations=['CPU greybox only; 12/12 author checks do not certify the blocked observation sightline.'])
    assert verify() == rows
    (OUT / 'checker.log').write_text(buf.getvalue(), 'utf8')
    (OUT / 'cpu.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf8')
    print(json.dumps({k:result[k] for k in ('files','cpuPassed','combinedShellClearance','contactBlocks','paneSlots')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
