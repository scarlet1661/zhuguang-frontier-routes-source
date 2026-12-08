"""Capture or reuse the ordinary MAIN701 berth reference for the MAIN706 assembly."""
import sys

import numpy as np
from PIL import Image

from candidate_review import game, observe_stop_request


def baseline(height):
    root=game.lab/'Automation/Evidence'
    release=game.read(root/'YardBoom701/normal-r2/static.json')
    folder=root/'Bench706/baseline'/str(height)
    receipt=folder/'captures.json'
    if not receipt.exists():
        observe_stop_request()
        game.capture('Cavern615',folder=folder,height=height,base_version=701,base_content_only=True)
    run=game.read(receipt)
    assert not run['testOnly'] and run['clientSha256']==release['hashes'][game.exe.as_posix()]
    shot,=[s for s in run['samples'] if s['file']=='berth-wide.png']
    assert run['images'][shot['file']]==game.digest(folder/shot['file'])
    refdir=root/'Access698/normal/shipping'/str(height)/'mine'
    reference=game.read(refdir/'captures.json')
    old,=[s for s in reference['samples'] if s['file']==shot['file']]
    for field in ('siteCameraCm','siteRoot','rotation','fov','exposure','external','phase'):
        assert old[field]==shot[field],field
    assert reference['images'][shot['file']]==game.digest(refdir/shot['file'])
    # Covers the entire proposed short chute and bin, with a margin on each side.
    box=tuple(round(v*height/720) for v in (350,180,412,251))
    with Image.open(folder/shot['file']) as current, Image.open(refdir/shot['file']) as original:
        assert current.size==original.size==(height*16//9,height)
        a,b=(np.asarray(im.convert('RGB').crop(box),dtype=np.int16) for im in (current,original))
    delta=np.abs(a-b).max(2)
    game.write(folder/'berth-reference.json',dict(release=701,source=run['images'][shot['file']],
               comparedTo698=reference['images'][shot['file']],sameCameraAndExposure=True,
               region=box,regionPixels=delta.size,changedPixels=int((delta!=0).sum()),
               maxChannelDelta=int(delta.max()),pixelsOver6=int((delta>6).sum())))
    print(height,run['images'][shot['file']],flush=True)


if __name__=='__main__':
    height=int(sys.argv[1])
    if height not in (720,1080):raise SystemExit('Choose 720 or 1080')
    baseline(height)
