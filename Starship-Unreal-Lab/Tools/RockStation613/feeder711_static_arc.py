"""Measure what's already moving in the recorded Shipping image where the ore would fall."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from feeder711 import family, out
from playable_study import read, write, digest


def sample(frames, a, b):
    # Positions in edge-origin screen coordinates; image samples are at pixel centres.
    points = np.linspace(a, b, max(2, round(np.linalg.norm(b-a)*4)+1)) - .5
    x, y = np.floor(points).astype(int).T
    dx, dy = (points - np.floor(points)).T
    values = ((1-dx)*(1-dy)*frames[:,y,x] + dx*(1-dy)*frames[:,y,x+1]
              + (1-dx)*dy*frames[:,y+1,x] + dx*dy*frames[:,y+1,x+1])
    return dict(temporalRms=float(np.sqrt(np.mean(values.var(axis=0)))),
                meanLuma=float(values.mean()),
                medianTemporalRange=float(np.median(np.ptp(values,axis=0))))


def run(h):
    folder = out/'uv/split/client-r2'/str(h)
    frames = read(folder/'captures.json')
    shots = [s for s in frames['samples'] if s['file'].startswith('rotor-')]
    assert len(shots)==32 and len({s['file'] for s in shots})==32
    times = [s['rotorSeconds'] for s in shots]
    assert np.allclose(np.diff(times),1/30.)
    scale=h/720
    bounds=np.rint(np.array([822,164,875,209])*scale).astype(int)
    crops=[]
    for shot in shots:
        image=folder/shot['file']
        assert digest(image)==frames['images'][shot['file']]
        with Image.open(image) as im:
            crops.append(np.array(im.convert('RGB').crop(tuple(bounds))))
    lum=np.stack(crops)@[.2126,.7152,.0722]
    arc=read(family/'motion-stream-fall-p0/data/arc-read-mp4.json')['segments']
    records={}
    for name,seg in arc.items():
        a,b=np.asarray(seg['screenPx'])*scale-bounds[:2]
        records[name]=sample(lum,a,b)
    # Place the reference on the static north wall to the right of the bin.
    a,b=np.array([[864.,179.],[864.,189.]])*scale-bounds[:2]
    records['adjacentRock']=sample(lum,a,b)
    delta=lum.std(axis=0)
    lo=int(np.argmin(lum.mean(axis=(1,2)))); hi=int(np.argmax(lum.mean(axis=(1,2))))
    images=[Image.fromarray(crops[i]) for i in (lo,hi)]
    images.append(Image.fromarray(np.uint8(np.clip(delta*16,0,255))).convert('RGB'))
    board=Image.new('RGB',(435,116),'#192026')
    pen=ImageDraw.Draw(board)
    for i,(pic,label) in enumerate(zip(images,(f'Frame {lo:02}',f'Frame {hi:02}','Temporal SD x16'))):
        board.paste(pic,(7+143*i,27));pen.text((7+143*i,7),label,fill='white')
    pen.text((7,96),f'{h}p  |  rotor moving, ore fixed  |  native-size crops',fill='white')
    board.save(folder/'static-ore-variation.png')
    return dict(frames=len(shots),seconds=times[-1]-times[0],roi=bounds.tolist(),
                captureReceiptSHA=digest(folder/'captures.json'),arc=records)


if __name__=='__main__':
    results={str(h):run(h) for h in (720,1080)}
    write(out/'uv/split/client-r2/static-ore-variation.json',dict(views=results,
        source='Linear weights on display RGB in 0..255. RMS over time around the local mean. Ore fixed in this build; compression and render pipeline differ from the author video.'))
    print(results)
