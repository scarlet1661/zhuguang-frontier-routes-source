"""Exercise the repair console in the normal client before updating the desktop build."""
import sys
from pathlib import Path

import robot324
from return309 import release, stability

release.OUT = release.E / 'RepairPanel326-r3/normal'
release.DEST = release.LAB / 'Builds/Wayfarer-Playable-326-r3'
COLOR_MODES=('workbench720','workbench1080','unload720','unload1080')


def review():
    program = robot324.review()
    colors = {}
    for mode in COLOR_MODES:
        receipt=release.read(release.OUT/f'{mode}.json')
        assert receipt['passed'] and receipt['sha256']==program and receipt['pid'] is None
        if mode.startswith('workbench'):
            filenames=('c2-trade.png','c2-ledger.png')
        else:
            filenames=tuple(f'c4-unload-{i}.png' for i in range(1,5))
        colors[mode]={name:check_palette(Path(receipt['output'])/name) for name in filenames}
    release.write(release.OUT.parent/'palette.json',dict(program=program,frames=colors))
    for height in (720,1080):
        run = release.read(release.OUT / f'patch{height}.json')
        rows = release.read(Path(run['output']) / 'phase-80.json')['presentationMetrics']['samples']
        for row, status in zip(rows, ('等待授权','接通旁路中','限功运行','限功运行'), strict=True):
            assert status in row['bench'] and '右机组 完好' in row['bench']
        assert rows[1]['port'] == 0 and '左机组 已隔离' in rows[1]['bench']
        assert .69 < rows[2]['port'] < .70 and '左机组 可用 69%' in rows[2]['bench']
    return program


def check_palette(frame):
    from PIL import Image
    import numpy as np
    with Image.open(frame) as image:
        rgb=np.asarray(image.convert('RGB'),dtype=np.int16)
    height,width=rgb.shape[:2]
    def crop(x1,y1,x2,y2):
        return rgb[y1*height//1080:y2*height//1080,x1*width//1920:x2*width//1920]
    def amber(area):
        return (abs(area-[255,181,71]).max(axis=2)<=5)
    # Active tab has a horizontal amber edge. The left navigation has a vertical one.
    tab=int(amber(crop(32,24,620,100)).sum(axis=1).max())
    row=int(amber(crop(44,135,78,550)).sum(axis=0).max())
    assert tab>=55*width/1920 and row>=20*height/1080,(frame,tab,row)
    plate=np.median(crop(110,720,195,880),axis=(0,1))
    # At 96% opacity the authored neutral charcoal can shift slightly with the scene behind it.
    assert max(abs(plate-[15,22,24]))<=12 and plate[2]-plate[0]<17,(frame,plate)
    return dict(frame=str(frame),sha256=release.sha(frame),tabAmberPixels=tab,rowAmberPixels=row,
                plateMedian=plate.tolist())


if __name__ == '__main__':
    mode, = sys.argv[1:]
    if mode == 'build':
        release.build(326)
    elif mode == 'stability':
        stability()
    elif mode in (*robot324.MODES,*COLOR_MODES):
        release.smoke(mode)
        if mode in COLOR_MODES:
            run=release.read(release.OUT/f'{mode}.json')
            filename='c2-trade.png' if mode.startswith('workbench') else 'c4-unload-1.png'
            check_palette(Path(run['output'])/filename)
    elif mode == 'review':
        review()
    elif mode == 'install':
        program = review()
        evidence = release.OUT.parent
        assert release.read(evidence/'visual-acceptance.json') == dict(program=program, passed=True)
        assert release.read(evidence/'stability/verified.json')['candidateAccepted']
        static = release.read(release.OUT/'static.json')
        assert static['sourceHashes'] == release.playable.candidate.hashes(release.LAB) and not static['testOnly']
        release.write(release.OUT/'visual-review.json',dict(passed=True,normalExecutableSHA=program))
        prev = release.playable
        prev.OUT, prev.DEST, prev.paths = release.OUT, release.DEST, release.paths
        prev.OLD = release.E/'Robot324-r3/normal/installed.json'
        prev.install(324,326)
    else:
        raise SystemExit('unknown operation')
