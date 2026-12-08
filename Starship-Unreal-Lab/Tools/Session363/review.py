"""Read-only acceptance of the MAIN362 author session and native image references."""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / 'Tools/Workflow'))
from handoff import verify
from builds import write
from PIL import Image
import numpy as np

ART = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-UI-11-emergency-return-v1'
PKG = ART / 'staging-main362'
OUT = LAB / 'Automation/Evidence/Session363'
SHA = 'dd993ce9814fdd0cd0de5701776ac10dee0f9b67141391127cca500d781c4b24'
read = lambda p: json.loads(p.read_text('utf-8-sig'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    entries = verify(PKG, SHA)
    refs = read(PKG / 'inputs.json')
    prior = ART / refs['reuses']['package']
    old = verify(prior, refs['reuses']['sha256sums'])
    data = read(PKG / 'data/session-states.json')
    shipped = read(PKG / 'data/o362.json')
    idx_path = LAB.parent / refs['originals362']['path']
    assert sha(idx_path) == refs['originals362']['sha256']
    idx = read(idx_path)
    assert idx['version'] == 362 and idx['actualShipping'] and idx['sourceImagesUnedited']
    native = {Path(v['path']).resolve(): v['sha256'] for group in idx['images'].values() for v in group.values()}
    snapshots = {}
    for key in ('receipt362', 'nativeValues'):
        ref = refs[key]
        snapshots[key] = {'expected': ref['sha256'], 'actual': sha(LAB.parent / ref['path'])}
    assert snapshots['nativeValues']['expected'] == snapshots['nativeValues']['actual']
    assert sha(LAB/'Docs/文案评审/玩家界面文案必读.md') == refs['copyRules']
    images = set()
    for sizes in data['img'].values():
        for rel in sizes.values():
            p = (PKG / rel).resolve()
            assert p.is_relative_to(prior) or p.is_relative_to(PKG)
            owner, sums = (prior, old) if p.is_relative_to(prior) else (PKG, entries)
            assert sha(p) == sums[p.relative_to(owner).as_posix()]
            images.add(p)
    original_count = 0
    differences = []
    for name, info in shipped['images'].items():
        image = PKG / 'player' / name
        height = int(name.rsplit('-', 1)[1][:-4])
        assert Image.open(image).size == (height * 16 // 9, height)
        if 'native' in info:
            original = (LAB.parent / info['native']).resolve()
            assert original in native and native[original] == info['sha256'] == sha(image) == sha(original)
            original_count += 1
        else:
            base = np.asarray(Image.open(PKG/'player'/f"{info['base']}-{height}.png").convert('RGB'), dtype=np.int16)
            source = np.asarray(Image.open(PKG/'player'/f"{info['from']}-{height}.png").convert('RGB'), dtype=np.int16)
            derived = np.asarray(Image.open(image).convert('RGB'), dtype=np.int16)
            x0,y0,x1,y1 = info['box']
            mask = np.zeros(base.shape[:2], bool);mask[y0:y1,x0:x1] = True
            assert np.array_equal(derived[~mask],base[~mask])
            assert np.array_equal(derived[mask],source[mask])
            border = max(1,round(8*height/1080))
            ring=np.zeros(mask.shape,bool);ring[y0-border:y1+border,x0-border:x1+border]=True;ring[mask]=False
            delta=float(np.abs(base-source)[ring].mean())
            assert delta < 1.5
            differences.append({'file':name,'outsideMaxDiff':0,'insideEqualsDonor':True,'ringMeanDifference':delta,'box':info['box']})
    assert len(entries)+1 == 62 and original_count == 36 and len(differences) == 6
    assert sum(p.is_relative_to(prior) for p in images) == 140
    for state, picture in refs['originals362']['byState'].items():
        assert data['states'][state]['img'] == picture
    native_values=read(LAB.parent/refs['nativeValues']['path'])
    for state in ('b4-arrive','b4-save-failed'):
        assert data['money'][data['states'][state]['at']]['credits']==f"{native_values['beforeCredits']} CR"
    for state in refs['originals362']['byState']:
        if state.startswith('b4-') and state not in ('b4-arrive','b4-save-failed'):
            assert data['money'][data['states'][state]['at']]['credits']==f"{native_values['afterCredits']} CR"
    assert '本帧未按 C' in data['states']['b4-first']['note']
    assert data['states']['b4-first']['refuse']['act:depart']=='还要卸 4 U。'
    assert data['states']['b4-yard']['on']['nav:账本']=='b4-ledger'
    write(OUT/'resources.json',dict(task='MAIN363',passed=True,package=str(PKG),sha256sums=SHA,files=len(entries)+1,
          referencedPreviousImages=140,byteIdenticalShippingImages=original_count,derivedImages=differences,sourceSnapshots=snapshots,
          productionChanges=False,authorSourceModified=False,graphicsRunThisRound=False))
    src=PKG/'source-main362/ss_shots.js'
    js=src.read_text('utf-8');needle='executablePath: EDGE, headless: true'
    assert js.count(needle)==1
    js=js.replace(needle,needle+", args: ['--disable-gpu', '--disable-gpu-compositing']")
    (OUT/'ss_shots_cpu.js').write_text(js,'utf-8')
    write(OUT/'browser-source.json',dict(path=str(src),sha256=sha(src),runner=str(OUT/'ss_shots_cpu.js'),
          change='Only headless GPU disabled; outputs outside frozen author package'))
    print(json.dumps(dict(passed=True,files=len(entries)+1,nativeImages=original_count,derivedImages=len(differences))))


if __name__ == '__main__':
    main()
