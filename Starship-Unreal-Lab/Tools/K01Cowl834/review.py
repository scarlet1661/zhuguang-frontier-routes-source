"""Publish the original-frame comparisons plus the matched grazing view of the joints."""
import json
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path.insert(0, str(LAB/'Tools'))
from K01Nozzle832 import review

OUT = LAB/'Automation/Evidence/K01Cowl834'
ALBUM = OUT/'review'
BASE = LAB/'Automation/Evidence/K01Cowl833/shipping/after'
CLOSE = 'joint-grazing.png'


def main():
    ALBUM.mkdir(parents=True, exist_ok=True)
    review.OUT = ALBUM
    original_sha = review.sha(review.REF)
    assert original_sha == '05ca4769ea0d7b1f1ff4948447e1f37ceb545d2ce36933ca4ded3eeeb4810f56'
    original = review.picture(review.REF).resize((1920,1080), Image.Resampling.LANCZOS)
    play = review.read(OUT/'playable.json')
    launcher = Path(play['launcher'])
    assert review.sha(launcher) == play['launcherSha256'] and not play['installedOnDesktop']
    assets = OUT/'assets'/launcher.parent.name.rsplit('-', 1)[1]
    imported = review.read(assets/'reopen.json')
    assert imported == review.read(assets/'import.json')
    spec = review.read(HERE/'model/manifest.json')['parts']
    hashes = {k:review.sha(HERE/'model'/v['fbx']) for k,v in spec.items()}
    assert set(hashes) == set(imported) and hashes == review.read(ALBUM/'clay-source.json')['modelHashes']
    clips = {}
    for h in (720,1080):
        after_dir = OUT/'shipping/after'/str(h)
        captures = review.read(after_dir/'captures.json')
        assert captures['clientSha256'] == play['binarySha256']
        for name in ([review.SIDE,review.REAR,CLOSE] if h==1080 else [review.SIDE,review.REAR]):
            src = (OUT/'shipping/before' if name==CLOSE else BASE)/str(h)
            before, cam, a = review.shipping(src, name)
            after, cam2, b = review.shipping(after_dir, name)
            assert cam == cam2 and before.size == after.size == (h*16//9,h)
            shot = next(s for s in captures['samples'] if s['file']==name)
            for k in spec:
                assert shot['meshParts'][k]['triangles']==imported[k]['triangles'] and shot['meshParts'][k]['collision']==0
            clips[f'{h}/{name}'] = dict(before=a, after=b, camera=cam)
            if h != 1080:
                continue
            if name == review.SIDE:
                for file, box, size, cols in [('boarding-detail.jpg',review.SIDE_CLOSE,(466,418),3),
                                             ('boarding-whole.jpg',review.SIDE_ALL,(1150,389),1)]:
                    review.board(file, [('选定原图',original.crop(box)),('改前   ·   MAIN833',before.crop(box)),
                                         ('改后   ·   MAIN834',after.crop(box))], *size, cols)
            else:
                if name == CLOSE:
                    file, box, size = 'joint-close.jpg',(530,68,1290,915),(570,635)
                else:
                    file, box, size = 'stern-detail.jpg',review.TAIL_CLOSE,(625,490)
                review.board(file, [('改前   ·   MAIN833 实拍',before.crop(box)),('改后   ·   MAIN834 实拍',after.crop(box))], *size, 2)
    rays = review.read(ALBUM/'roof-rays-after.json')['outerPaintCoverage']
    assert all(r['socketInFront']==0 for r in rays.values())
    geometry = review.read(HERE/'model/visibility.json')
    assert geometry['meshHashes'] == hashes
    assert all(count>0 for members in geometry['connections'].values() for count in members.values())
    assert all(count==0 for count in geometry['outletSleeveTriangleCrossings'].values())
    assert all(core['oldSamplesBlocked']==0 for core in geometry['sternCores'].values())
    result = dict(reference=str(review.REF), referenceSHA256=original_sha, meshes=hashes, clientCameraPairs=clips,
                  paintProbe=rays, native=str(assets/'reopen.json'), launcher=str(launcher),
                  seamGeometry=str(HERE/'model/visibility.json'), beforePaintProbe=str(ALBUM/'roof-rays-before.json'),
                  isolatedSave=play['isolatedSave'], desktopInstalled=False)
    (ALBUM/'acceptance.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf8')
    print('Verified three meshes, five matched camera pairs and isolated launcher.')


if __name__ == '__main__':
    main()
