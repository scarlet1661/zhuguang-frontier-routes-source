"""Make the two matched client comparisons and link them to the isolated build."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageStat

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path.insert(0, str(LAB / 'Tools'))
from K01Nozzle832 import review as prior

OUT = LAB / 'Automation/Evidence/K01Cowl833'
ALBUM = OUT / 'review'
BASE = prior.CASE / 'shipping/after'


def comparison():
    ALBUM.mkdir(parents=True, exist_ok=True)
    prior.OUT = ALBUM
    reference = prior.REF
    assert prior.sha(reference) == '05ca4769ea0d7b1f1ff4948447e1f37ceb545d2ce36933ca4ded3eeeb4810f56'
    original = prior.picture(reference).resize((1920, 1080), Image.Resampling.LANCZOS)
    receipt = {}
    for height in (720, 1080):
        for name in (prior.SIDE, prior.REAR):
            before, camera, before_id = prior.shipping(BASE / str(height), name)
            after, current_camera, after_id = prior.shipping(OUT / 'shipping/after' / str(height), name)
            assert camera == current_camera
            assert before.size == after.size == (height * 16 // 9, height)
            receipt[f'{height}/{name}'] = dict(before=before_id, after=after_id, camera=camera)
            if height == 720:
                continue
            old = '上版   ·   MAIN832 实拍'
            new = '本版   ·   MAIN833 实拍'
            if name == prior.SIDE:
                # These are fixed frame coordinates on the cowl, so the samples
                # stay comparable when the geometry or finish changes.
                for x, y in [(438, 490), (442, 496), (449, 543), (449, 560), (439, 608)]:
                    patch = (x-2, y-2, x+3, y+3)
                    sample = {label: ImageStat.Stat(im.crop(patch)).median for label, im in
                              [('reference', original), ('MAIN832', before), ('MAIN833', after)]}
                    receipt[f'{height}/{name}'].setdefault('patchMedianRGB5x5', {})[f'{x},{y}'] = sample
                for file, box, w, h, columns in [
                    ('boarding-detail.jpg', prior.SIDE_CLOSE, 466, 418, 3),
                    ('boarding-whole.jpg', prior.SIDE_ALL, 1150, 389, 1),
                ]:
                    prior.board(file, [('选定原图   ·   设计参考', original.crop(box)),
                                (old, before.crop(box)), (new, after.crop(box))], w, h, columns)
            else:
                for file, box, w, h in [
                    ('stern-detail.jpg', prior.TAIL_CLOSE, 624, 490),
                    ('stern-whole.jpg', prior.TAIL_ALL, 890, 479),
                ]:
                    prior.board(file, [(old, before.crop(box)), (new, after.crop(box))], w, h, 2)
    return receipt


def main():
    pairs = comparison()
    playable = prior.read(OUT / 'playable.json')
    launcher = Path(playable['launcher'])
    assert launcher.is_file() and prior.sha(launcher) == playable['launcherSha256']
    assert playable['installedOnDesktop'] is False
    assert Path(playable['isolatedSave']).is_relative_to(launcher.parent)
    assets = OUT / 'assets' / launcher.parent.name.rsplit('-', 1)[1]
    native = prior.read(assets / 'reopen.json')
    assert native == prior.read(assets / 'import.json')
    model = prior.read(HERE / 'model/manifest.json')['parts']
    assert set(native) == set(model)
    hashes = {key: prior.sha(HERE / 'model' / part['fbx']) for key, part in model.items()}
    assert hashes == {key: part['sha256'] for key, part in model.items()}
    assert hashes == prior.read(ALBUM / 'clay-source.json')['modelHashes']
    shape = prior.read(HERE / 'model/visibility.json')
    assert hashes == shape['meshHashes']
    assert all(core['oldSamplesBlocked'] == 0 for core in shape['sternCores'].values())
    for height in (720, 1080):
        folder = OUT / 'shipping/after' / str(height)
        metrics = prior.read(folder / 'captures.json')
        assert metrics['clientSha256'] == playable['binarySha256']
        for shot in metrics['samples']:
            baseline = prior.read(BASE / str(height) / 'captures.json')['samples']
            old = next(s for s in baseline if s['file'] == shot['file'])
            for key in model:
                active = shot['meshParts'][key]
                assert active['triangles'] == native[key]['triangles'] and active['collision'] == 0
            for key in ('part_02513', 'part_02514', 'forward'):
                assert shot['meshParts'][key] == old['meshParts'][key]
    receipt = dict(reference=str(prior.REF), referenceSHA256=prior.sha(prior.REF),
                   meshes=hashes, native=str(assets/'reopen.json'), comparisons=pairs,
                   protectedHull=shape['protectedHull'], coreSightlines=shape['sternCores'],
                   launcher=str(launcher), isolatedSave=playable['isolatedSave'], desktopInstalled=False)
    (ALBUM/'acceptance.json').write_text(json.dumps(receipt, indent=2, ensure_ascii=False), encoding='utf8')
    print('Verified reference, 4 matched client pairs, final meshes and isolated launcher.')


if __name__ == '__main__':
    main()
