"""Pair actual MAIN834 and MAIN835 Shipping stills; retain the design reference separately."""
import json
import sys
from pathlib import Path

from PIL import Image


HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path.insert(0, str(LAB / 'Tools'))
from K01Nozzle832 import review as photos

EVIDENCE = LAB / 'Automation/Evidence'
BASE = EVIDENCE / 'K01Cowl834/shipping/after'
CASE = EVIDENCE / 'K01Cowl835'
OUT = CASE / 'review'
CLOSE = 'joint-grazing.png'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    photos.OUT = OUT
    ref = photos.picture(photos.REF).resize((1920, 1080), Image.Resampling.LANCZOS)
    ref_sha = photos.sha(photos.REF)
    assert ref_sha == '05ca4769ea0d7b1f1ff4948447e1f37ceb545d2ce36933ca4ded3eeeb4810f56'
    model = HERE / 'model'
    parts = photos.read(model / 'manifest.json')['parts']
    hashes = {key: photos.sha(model / spec['fbx']) for key, spec in parts.items()}
    assert hashes == {key: spec['sha256'] for key, spec in parts.items()}
    clay = photos.read(OUT / 'clay-source.json')
    assert clay['modelHashes'] == hashes
    visibility = photos.read(OUT / 'joint-visibility.json')
    assert visibility['hashes'] == hashes
    assert all(not ray['newlyOpen'] for ray in visibility['joints'].values())
    assert all(not core['lost'] for core in visibility['sternCores'].values())
    expected_faces = {'1085,253':'K01_CastSlate','1092,271':'K01_SageFrame',
                      '1100,251':'K01_SageFrame','1074,546':'K01_SageFrame'}
    assert all(visibility['shoulderPaintProbes'][k]['slot'] == v for k,v in expected_faces.items())
    assembly = photos.read(model / 'assembly-check.json')
    assert assembly['meshHashes'] == hashes
    for side in assembly['joints'].values():
        joints = side['interfaceCrossings']
        # The outer rail joins edge-to-edge. The hidden flange joints overlap.
        assert joints['Sill-OriginalRail'] == 0
        assert len(side['originalRailEdgeDistanceCm']) == 6
        assert max(max(pair) for pair in side['originalRailEdgeDistanceCm']) < .01
        assert all(value > 0 for name,value in joints.items() if name != 'Sill-OriginalRail')
        assert all(value == 0 for value in side['ringCrossings'].values())
    play = photos.read(CASE / 'playable.json')
    assert photos.sha(Path(play['launcher'])) == play['launcherSha256']
    assert not play['installedOnDesktop']
    comparisons = {}
    for h in (720, 1080):
        target = CASE / 'shipping/after' / str(h)
        captures = photos.read(target / 'captures.json')
        assert captures['clientSha256'] == play['binarySha256']
        for name in ([photos.SIDE, photos.REAR, CLOSE] if h == 1080 else [photos.SIDE, photos.REAR]):
            old, camera, source = photos.shipping(BASE / str(h), name)
            new, matched, result = photos.shipping(target, name)
            assert old.size == new.size == (h * 16 // 9, h)
            assert camera == matched
            shot = next(s for s in captures['samples'] if s['file'] == name)
            for key, spec in parts.items():
                actual = shot['meshParts'][key]
                assert actual['triangles'] == spec['triangles'] and actual['collision'] == 0, (key, actual)
            comparisons[f'{h}/{name}'] = dict(before=source, after=result, camera=camera)
            if h != 1080:
                continue
            before, after = '改前  ·  MAIN834 实拍', '改后  ·  MAIN835 实拍'
            if name == photos.SIDE:
                # Include the shoulder and the first run of the pale sill in one frame.
                region = (362, 414, 717, 658)
                panels = [('选定原图  ·  设计参考', ref.crop(region)),
                          (before, old.crop(region)), (after, new.crop(region))]
                photos.board('side-reference.jpg', panels, 485, 334, 3)
                photos.board('boarding-whole.jpg', [(before, old.crop(photos.SIDE_ALL)),
                             (after, new.crop(photos.SIDE_ALL))], 1070, 363, 1)
            else:
                region = (465, 60, 1355, 906) if name == CLOSE else photos.TAIL_CLOSE
                size = (595, 566) if name == CLOSE else (625, 490)
                filename = 'joint-close.jpg' if name == CLOSE else 'stern-detail.jpg'
                photos.board(filename, [(before, old.crop(region)), (after, new.crop(region))], *size, 2)
    tiles = []
    for view, label in [('side', '登船侧'), ('rear', '尾斜')]:
        for state, what in [('assembly', '装配灰模'), ('parts', '改动面单独显示')]:
            tiles.append((f'{label}  ·  {what}', photos.picture(OUT / f'clay-{view}-{state}.png')))
    photos.board('assembly-clay.jpg', tiles, 580, 404, 2)
    report = dict(baseline='MAIN834', reference=str(photos.REF), referenceSHA256=ref_sha,
                  candidateFBX=hashes, launcher=play['launcher'], desktopInstalled=play['installedOnDesktop'],
                  assemblyCheck=str(model / 'assembly-check.json'), visibilityCheck=str(OUT / 'joint-visibility.json'),
                  matchedClientPhotos=comparisons)
    (OUT / 'review.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'{len(comparisons)} camera pairs and {len(parts)} runtime mesh identities verified')


if __name__ == '__main__':
    main()
