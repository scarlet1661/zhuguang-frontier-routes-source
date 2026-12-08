"""Read-only MAIN359/r1 resource review; all output stays in engineering evidence."""
from pathlib import Path
import hashlib
import json
import sys

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / 'Tools/Workflow'))
from handoff import verify
from builds import write
from PIL import Image
import numpy as np

ART = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-UI-11-emergency-return-v1'
OLD, NEW = ART / 'staging-main359', ART / 'staging-main359r1'
OUT = LAB / 'Automation/Evidence/Delivery361'
IDENTITIES = {
    OLD: 'c1b645cc6c5202f7f840404b7ee2846b56fe8a859b465e30a182add29b89c825',
    NEW: '7a8fa3a88e8e47be2972dd92ba5709e18835727c5e93e2edc416ebf238ac8a1e',
}

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):
    return json.loads(p.read_text('utf-8-sig'))

def main():
    entries = {p: verify(p, h) for p, h in IDENTITIES.items()}
    assert [len(entries[p]) + 1 for p in (OLD, NEW)] == [166, 24]
    d = read(NEW / 'data/session-states.json')
    references = {}
    for sizes in d['img'].values():
        for rel in sizes.values():
            p = (NEW / rel).resolve()
            assert p.is_relative_to(OLD) or p.is_relative_to(NEW)
            root = OLD if p.is_relative_to(OLD) else NEW
            name = p.relative_to(root).as_posix()
            assert sha(p) == entries[root][name]
            references[str(p)] = sha(p)
    reused = [p for p in references if Path(p).is_relative_to(OLD)]
    assert len(reused) == 140 and len(references) == 144
    bases = read(NEW / 'data/b4.json')['bases']
    for spec in bases.values():
        assert sha(ART / spec['path']) == spec['sha256']
    changes = []
    for height in (720, 1080):
        scale = height / 1080
        for item, base in [('b4-yard', 'hv-f2-yard'), ('b4-ledger', 'hv-ledger')]:
            target = NEW / f'player/{item}-{height}.png'
            original = OLD / f'player/{base}-{height}.png'
            a = np.array(Image.open(target).convert('RGB'), dtype=np.int16)
            b = np.array(Image.open(original).convert('RGB'), dtype=np.int16)
            assert a.shape == b.shape == (height, height * 16 // 9, 3)
            boxes = [(878, 36, 997, 80)]
            if item == 'b4-ledger':
                boxes += [(1055, 185, 1205, 225), (1055, 242, 1205, 281),
                          # The four-digit blank underline replaces a single zero,
                          # so it begins left of the original zero glyph bounds.
                          (1055, 298, 1205, 338), (1055, 354, 1205, 394),
                          (1715, 185, 1878, 225), (1715, 242, 1878, 281),
                          (1715, 298, 1878, 338), (360, 405, 605, 451)]
            mask = np.zeros(a.shape[:2], dtype=bool)
            for box in boxes:
                x0, y0, x1, y1 = [round(v * scale) for v in box]
                mask[y0:y1, x0:x1] = True
            diff = np.abs(a - b)
            outside = int(diff[~mask].max())
            assert outside == 0, (target, outside)
            changes.append(dict(path=str(target), sha256=sha(target), base=str(original),
                                baseSha256=sha(original), outsideDeclaredRegionsMax=outside,
                                changedPixels=int(np.any(diff, axis=2).sum())))
    old_receipt = LAB / 'Docs/ArtContracts/ART-UI-11-session-main360-review.json'
    prior = read(old_receipt)
    assert prior['packageSha256sums'] == IDENTITIES[OLD] and not prior['blockingAuthorRepairs']
    result = dict(task='MAIN361', passed=True, packages={str(p): dict(sha256sums=h, files=len(entries[p])+1)
                  for p,h in IDENTITIES.items()}, reusedImages=140, newImages=changes,
                  oldReviewReused=dict(path=str(old_receipt), sha256=sha(old_receipt)),
                  sourceModified=False, gpuVerified=False)
    write(OUT / 'resources.json', result)
    source = NEW / 'source-main359r1/ss_shots.js'
    js = source.read_text('utf-8')
    old = 'executablePath: EDGE, headless: true'
    assert js.count(old) == 1
    js = js.replace(old, old + ", args: ['--disable-gpu', '--disable-gpu-compositing']")
    (OUT / 'ss_shots_cpu.js').write_text(js, encoding='utf-8')
    write(OUT / 'browser-source.json', dict(source=str(source), sha256=sha(source),
          runner=str(OUT/'ss_shots_cpu.js'), runnerSha256=sha(OUT/'ss_shots_cpu.js'),
          onlyChange='Headless Edge GPU disabled; output is outside author package'))
    print(json.dumps({'passed':True, 'reusedImages':140, 'newImages':4},ensure_ascii=False))

if __name__ == '__main__':
    main()
