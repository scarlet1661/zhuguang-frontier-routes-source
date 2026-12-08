"""Isolate the formed wall display on bin 011 and compare it with the released berth."""
import os
from pathlib import Path
import sys

if __name__ == '__main__' and sys.argv[1:] == ['compile']:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'UI298'))
    import release

from candidate_review import game, observe_stop_request
from Workflow import plan
from Workflow.resource_budget import reserve

lab = game.lab
out = lab / 'Automation/Evidence/BinFold715'
base = lab / 'Automation/Evidence/Cluster714/normal'
package = lab.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1/candidate-bin011-wall-fold-p0'
asset = '/Game/World428/OreBin714/Meshes/SM_W04_Mine_OreBin011Fold'
shared = '/Game/World428/OreBin611/Meshes/SM_W04_Mine_OreBin'
key = 'WayfarerRuntime/Private/WayfarerOuterArt.cpp'


def admit():
    import numpy as np
    from bin_shell_seams import unpack
    manifest = package / 'SHA256SUMS.txt'
    assert game.digest(manifest) == '5002d1c4cf9f3e2614a6cca55fe1d6f34cd51b43cee33482e599a3a100742406'
    for line in manifest.read_text('utf-8').splitlines():
        sha, name = line.split('  ', 1)
        assert game.digest(package / name) == sha, name
    binding = game.read(package / 'data/binding.json')['newDisplay']
    stock = game.read(lab / 'Automation/Evidence/OreBin611/admission.json')
    fbx = package / binding['fbx']
    assert game.digest(Path(stock['fbx'])) == stock['sha256']
    original, folded = unpack(Path(stock['fbx'])), unpack(fbx)
    protected = np.delete(np.arange(800), [115, 116])
    for field in ('tris', 'slots', 'normals', 'uv'):
        np.testing.assert_array_equal(original[field][protected], folded[field][protected])
    for extreme in (np.min, np.max):
        np.testing.assert_array_equal(extreme(original['vertices'], axis=0), extreme(folded['vertices'], axis=0))
    assert folded['names'] == stock['slots'] and len(folded['tris']) == 816
    assert [s['material'] for s in binding['slots']] == stock['materials']
    assert game.digest(fbx) == binding['sha256']
    out.mkdir(parents=True, exist_ok=True)
    game.write(out / 'admission.json', dict(fbx=str(fbx), sha256=game.digest(fbx), new=816, slots=stock['slots'],
        materials=stock['materials'], original=stock['sha256'], protectedFaces=len(protected), sameBounds=True,
        manifest=game.digest(manifest), installed=False))


def prepare():
    rec = game.read(out / 'admission.json')
    assert game.digest(Path(rec['fbx'])) == rec['sha256']
    game.guard.idle(game.host)
    folder = out / 'native'
    folder.mkdir(exist_ok=True)
    for phase in ('create', 'reopen'):
        if (folder / (phase+'.json')).exists():
            continue
        env = dict(os.environ, WF611_LAB=str(lab), WF611_PHASE=phase, WF_BIN011_FOLD='1', WAYFARER_COMMANDLET='1')
        with reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'), game.project, '-run=pythonscript',
                '-script='+str(lab/'Tools/OreBin611/native.py'), *game.guard.FLAGS], game.host, phase, folder, env)
    native = game.read(folder/'reopen.json')
    assert native == game.read(folder/'create.json') and native['asset'] == asset and native['passed']
    game.write(out/'asset.json', dict(asset=asset, meshInput=rec['sha256']))


def sources():
    baseline = game.read(base/'static.json')['sourceHashes']
    pins = game.read(base/'acceptance-plan.json')['options']['baseline_sources']
    current = {k: lab / plan.SOURCE / k for k in baseline}
    for k, path in pins.items():
        current[k] = lab / path
    for k,p in current.items():
        assert game.digest(p) == baseline[k], k
    text = current[key].read_text('utf-8')
    anchor = '            const bool Loader='
    assert text.count(anchor) == 1 and text.count('!Connection && !OreBin &&') == 1
    text = text.replace(anchor, '            const bool FoldedBin=P.Id==TEXT("belt_mine/011") && P.Site==TEXT("belt_mine") && P.Lod==1 &&\n'
        '                Path==TEXT("/Game/World428/Placed/SM_W04_Mine_OreBin") &&\n'
        f'                VisualPath==TEXT("{asset}");\n'+anchor)
    text = text.replace('!Connection && !OreBin &&', '!Connection && !OreBin && !FoldedBin &&')
    staged = out/'source/WayfarerOuterArt.cpp'
    staged.parent.mkdir(parents=True, exist_ok=True)
    staged.write_bytes(text.encode('utf-8'))
    return {**{k:current[k] for k in pins}, key:staged}


def cook():
    layout = lab/'Content/World428/Data/assembly.json'
    packaged = game.read(lab/'Automation/Evidence/YardBoom701/normal-r2/packaged-world/review.json')
    original_pak = 'WayfarerCandidate/Content/Paks/WayfarerCandidate-Windows.pak'
    assert packaged['passed'] and game.read(base/'static.json')['hashes'][original_pak] == packaged['pak']['sha256']
    assert game.digest(layout) == packaged['actual']['sha256']
    table = game.read(layout)
    rows = {row['id']:row for row in table['pieces']}
    for suffix in ('010', '011', '012'):
        row = rows['belt_mine/'+suffix]
        assert row['visualAsset'] == shared and row['asset'] == '/Game/World428/Placed/SM_W04_Mine_OreBin'
    rows['belt_mine/011']['visualAsset'] = asset
    game.bundle(out, Path(asset[6:]), 'BinFold715Cook', assembly=table)


def compare():
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    controls = game.read(base.parent/'bin-wall/controls.json')['frames']
    views = package/'views'
    def luma(im):
        return np.asarray(im.convert('L'), dtype=np.int16)
    def delta(height):
        before, after = [Image.open(views/f'berth-wide_material_{which}_720.png') for which in ('before','after')]
        field = luma(after)-luma(before)
        return np.asarray(Image.fromarray(field.astype('float32')).resize(
            (height*16//9, height), resample=Image.Resampling.NEAREST))
    measures = {}
    for h in (720,1080):
        images, samples = [], []
        for root in (base, out):
            folder = root/'shipping'/str(h)
            receipt = game.read(folder/'captures.json')
            shot = folder/'berth-wide.png'
            assert game.digest(shot) == receipt['images'][shot.name]
            images.append(Image.open(shot).convert('RGB'))
            samples.append(next(r for r in receipt['samples'] if r['file'] == shot.name))
        assert all(samples[0][k] == samples[1][k] for k in ('fov','exposure','siteRoot','siteCameraCm','rotation'))
        diff = luma(images[1])-luma(images[0])
        predicted = delta(h)
        regions = controls[str(h)]['regions']
        stats = {}
        for name,region in regions.items():
            x,y,r,b = region['boxXYXY']
            change = diff[y:b,x:r]
            stats[name] = dict(absMedianP95=np.percentile(abs(change),[50,95]).tolist(),
                              over8=int((abs(change)>8).sum()))
            if name == '011':
                estimate = predicted[y:b,x:r]
                for mask,keyname in ((estimate < -8,'foldIn'),(estimate > 8,'return')):
                    stats[name][keyname] = dict(pixels=int(mask.sum()),observedMedian=float(np.median(change[mask])))
                w,hh = r-x,b-y
                board = Image.new('RGB',(w*2+12,hh+30),'#21272b')
                draw = ImageDraw.Draw(board)
                font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
                for i,(im,label) in enumerate(zip(images,('MAIN714 现装','011 独立折板'))):
                    off=i*(w+12)
                    board.paste(im.crop((x,y,r,b)),(off,30))
                    draw.text((off+3,4),label,font=font,fill='white')
                board.save(out/f'pair-{h}.png')
        measures[str(h)] = stats
    game.write(out/'comparison.json',measures)


if __name__ == '__main__':
    observe_stop_request()
    action, = sys.argv[1:]
    if action == 'admit':
        admit()
        sources()
    elif action == 'import':
        prepare()
    elif action == 'compile':
        from beacon_distance671 import build
        changes = sources()
        with reserve('build'):
            build(out/'build', 714, isolated_sources=changes)
        expected = game.read(base/'static.json')['sourceHashes'] | {key:game.digest(changes[key])}
        assert game.read(out/'build/build.json')['sourceHashes'] == expected
    elif action == 'cook':
        cook()
    elif action == 'compare':
        compare()
    elif action in ('720','1080'):
        record = game.read(out/'build/build.json')
        binary = out/'build'/record['binary']
        assert game.digest(binary) == record['sha256']
        game.capture('Cavern615', binary=binary, folder=out/'shipping'/action, bundle_dir=out/'bundle',
                     height=int(action), base_version=714, fixed_step=True)
    else:
        raise ValueError(action)
