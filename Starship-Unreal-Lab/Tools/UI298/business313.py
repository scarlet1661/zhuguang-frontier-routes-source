"""Check post-delivery refits and next-order selection on the public workbenches."""
import ctypes
import sys
from pathlib import Path

from PIL import Image
from return309 import release, stability

OUT = release.E / 'Business313'
release.OUT = OUT / 'normal'
release.DEST = release.LAB / 'Builds/Wayfarer-Preview-313'


def review():
    program = release.read(release.OUT / 'plan.json')['normalExecutableSHA']
    views = {}
    for h, cost in ((720, 700), (1080, 800)):
        run = release.read(release.OUT / f'business{h}.json')
        assert run['passed'] and run['phases'] == [64, 65] and run['sha256'] == program
        assert not any(run[k] for k in ('nativeWindows', 'osInput', 'personalSaveAccessed'))
        folder = Path(run['output'])
        rows = {r['event']: r for phase in run['phases'] for r in release.read(folder / f'phase-{phase}.json')['presentationMetrics']['images']}
        for name in ('ledger', 'settled-order', 'quote', 'cancelled', 'failed'):
            assert rows[name]['cash'] == 2933 and rows[name]['grade'] == 0
            assert rows[name]['ledgerRows'] == rows['ledger']['ledgerRows']
        for name in ('installed', 'investment', 'reopened', 'offers'):
            assert rows[name]['cash'] == 2933-cost and rows[name]['grade'] == 1
        assert rows['reopened']['ledgerRows'] == rows['ledger']['ledgerRows']+1
        assert rows['quote']['nextRisk'] == rows['installed']['nextRisk'] == 0
        assert abs(rows['reopened']['warmRate'] - (.12 if h == 720 else .18)) < 1e-6
        assert '625 CR' in rows['settled-order']['texts'] and '净收入上限' not in rows['settled-order']['texts']
        assert rows['failed']['texts'].count('改装未保存，余额和等级未变。') == 1
        assert f'-{cost} CR' in rows['investment']['texts']
        for r in rows.values():
            file = folder / r['file']
            with Image.open(file) as img:
                assert img.size == (h*16//9, h)
            r['sha256'] = release.sha(file)
        views[str(h)] = dict(directory=str(folder.relative_to(release.LAB)), frames=rows)
    release.write(OUT/'review.json', dict(passed=True, program=program, views=views))


if __name__ == '__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    mode, = sys.argv[1:]
    if mode == 'build':
        release.build(313, desktop_candidate=False)
    elif mode in ('business720', 'business1080', 'flow'):
        release.smoke(mode)
    elif mode == 'review':
        review()
    elif mode == 'stability':
        stability()
    else:
        raise SystemExit('build | business720 | business1080 | flow | review | stability')
