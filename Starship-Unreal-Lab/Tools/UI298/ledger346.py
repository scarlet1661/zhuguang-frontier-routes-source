"""Ship the mine settlement ledger on the established desktop profile."""
import ctypes
import sys
from pathlib import Path

from return309 import release, stability

OFFERS = '--offers' in sys.argv
if OFFERS:
    sys.argv.remove('--offers')
FINAL_FACTORY = '--factory-final' in sys.argv
if FINAL_FACTORY:
    sys.argv.remove('--factory-final')
FACTORY = FINAL_FACTORY or '--factory' in sys.argv
if '--factory' in sys.argv:
    sys.argv.remove('--factory')
PARTS_FINAL = "--parts-final" in sys.argv
if PARTS_FINAL:
    sys.argv.remove("--parts-final")
PARTS = PARTS_FINAL or "--parts" in sys.argv
if "--parts" in sys.argv:
    sys.argv.remove("--parts")
VERSION = 349 if PARTS else 348 if FACTORY else 347 if OFFERS else 346
release.OUT = release.E / ('Parts349-r2' if PARTS_FINAL else 'Parts349' if PARTS else 'Ore348-r3' if FINAL_FACTORY else 'Ore348-r2' if FACTORY else 'Offers347-r2' if OFFERS else 'Ledger346') / 'normal'
release.DEST = release.LAB / (f'Builds/Wayfarer-Playable-{VERSION}' + ('-r3' if FINAL_FACTORY else '-r2' if (PARTS_FINAL or FACTORY or OFFERS) else ''))
MODES = ('parts720','parts1080','ore720','flow','1080') if PARTS else ('ore720','ore1080','flow','1080') if FACTORY else ('offers720', 'offers1080', 'flow', '1080') if OFFERS else ('ledger720', 'ledger1080', 'flow', '1080')


def install():
    out = release.OUT
    plan = release.read(out / 'plan.json')
    assert plan['version'] == VERSION and plan['hostRestored'] and not plan['testOnly']
    digest = plan['normalExecutableSHA']
    review = release.read(out / 'visual-review.json')
    assert review['passed'] and review['normalExecutableSHA'] == digest
    for mode in MODES:
        name = 'flight1080' if mode == '1080' else mode
        run = release.read(out / (name + '.json'))
        assert run['passed'] and run['pid'] is None and run['sha256'] == digest
        assert not any(run.get(k) for k in ('personalSaveAccessed', 'nativeWindows', 'osInput'))
        if mode.startswith("parts"):
            folder=Path(run["output"])
            assert run["phases"]==[89,90] and set(review[mode])=={f"parts-{k}.png" for k in ("accepted","away","ready","collected","sell","sold")}
            assert all(release.sha(folder/file)==stamp for file,stamp in review[mode].items())
            if PARTS_FINAL:
                frames = release.read(folder / 'phase-89.json')['presentationMetrics']['images']
                notices = {row['file']: row['notices'] for row in frames}
                for image, text in [('parts-ready.png', '已停靠'), ('parts-collected.png', '已领配件 4 U')]:
                    assert any(n['text'] == text and 0 < n['h'] <= 1.65 * n['fontPx'] for n in notices[image]), (mode, image, notices[image])
        elif mode.startswith(('ledger','offers','ore')):
            folder = Path(run['output'])
            assert run['phases'] == ([87,88] if mode.startswith("ore") else [86])
            frames = ('settled','history','offer','away','loading','ready') if OFFERS else ('settled','history','offer','loading')
            screenshots = {f'mine-{k}.png' for k in frames}
            if mode.startswith("ore"):
                screenshots = {f'ore-{k}.png' for k in ('arrived','unloading','ledger','factory','quote','factory-offer','processing')}
            assert set(review[mode]) == screenshots
            assert all(release.sha(folder / file) == review[mode][file] for file in screenshots)
    assert release.read(out.parent / 'stability/verified.json')['candidateAccepted']
    assert release.read(out / 'static.json')['sourceHashes'] == release.playable.candidate.hashes(release.LAB)
    client = release.playable
    client.OUT, client.DEST, client.paths = out, release.DEST, release.paths
    client.OLD = release.E / ('Ore348-r3' if PARTS else 'Offers347-r2' if FACTORY else 'Ledger346' if OFFERS else 'Supply345') / 'normal/installed.json'
    client.install(VERSION-1, VERSION)


if __name__ == '__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    mode, = sys.argv[1:]
    if mode == 'build':
        release.build(VERSION)
    elif mode in MODES:
        release.smoke(mode)
    elif mode == 'stability':
        if PARTS:
            from parts349_native import run
            run(release.OUT.parent)
        else:
            stability()
    elif mode == 'install':
        install()
    else:
        raise ValueError(mode)
