"""Record and measure moving gate lights around their 300 m model change."""
import sys

from beacon_distance671 import build, evidence

out = evidence/'Beacon672/r2'


def capture(height):
    from review666 import game, seed
    from candidate_review import observe_stop_request
    observe_stop_request()
    record = game.read(out/'build.json')
    binary = out/record['binary']
    assert record['hostRestored'] and game.digest(binary) == record['sha256']
    game.capture('BeaconMotion', binary=binary, folder=out/str(height), height=height,
                 base_version=668, base_content_only=True, seed=seed)


def review(height):
    from review666 import game
    import numpy as np
    from PIL import Image, ImageDraw
    from beacon664_compare import project, unpack

    folder = out/str(height)
    receipt = game.read(folder/'captures.json')
    assert receipt['clientSha256'] == game.read(out/'build.json')['sha256']
    samples = receipt['samples']
    hashes = receipt['images']
    art = game.lab.parent/'Starship-Interior/artifacts/gameplay-art'
    mesh = unpack(next(art.glob('ART-WORLD-02-*/staging-p1/fbx/SM_W02_Relay_MastBeacons_C0_LOD2.fbx')))
    lens = mesh['tris'][mesh['slots']==1]
    rows = {r['id']:r for r in game.read(evidence/'Beacon666/assembly-candidate.json')['pieces']
            if r.get('nearVisualAsset')}
    readings = {key:[] for key in rows}
    for s in samples:
        path = folder/s['file']
        assert game.digest(path) == hashes[s['file']]
        with Image.open(path) as frame:
            assert frame.height == height
            for light in s['lights']:
                if abs(light['distance']-300)>15:
                    continue
                key = light['id']
                xy = project(lens, rows[key], s, frame.size).reshape(-1,2)
                box = tuple(map(int,np.r_[np.floor(xy.min(0))-4,np.ceil(xy.max(0))+5]))
                assert 0<=box[0]<box[2]<=frame.width and 0<=box[1]<box[3]<=frame.height, box
                rgb = np.asarray(frame.crop(box).convert('RGB'),dtype=np.int16)
                orange = (rgb[:,:,0]>175) & (rgb[:,:,0]-rgb[:,:,1]>45)
                readings[key].append(dict(file=path.name,tick=s['tick'],s=s['s'],m=light['distance'],
                                          near=light['near'],orange=int(orange.sum()),box=box))
    sheet = Image.new('RGB',(520,165),'#202328')
    draw = ImageDraw.Draw(sheet)
    events = {}
    for row,(key,seq) in enumerate(readings.items()):
        changes = [i for i in range(1,len(seq)) if seq[i]['near'] != seq[i-1]['near']]
        assert len(changes)==1 and seq[changes[0]]['near'], (key,changes)
        i = changes[0]
        surrounding = seq[i-2:i+3]
        assert len(surrounding)==5 and all(b['tick']==a['tick']+1 for a,b in zip(surrounding,surrounding[1:])), surrounding
        events[key] = surrounding
        for j,entry in enumerate(surrounding):
            with Image.open(folder/entry['file']) as im:
                tile = im.crop(entry['box'])
                x,y = j*104, row*80
                sheet.paste(tile,(x+12,y+8))
                draw.text((x+4,y+48),f"{entry['m']:.1f}m {entry['orange']}px",fill='white')
    sheet.save(folder/'switch-strip.png')
    game.write(folder/'switch-review.json',dict(source=receipt['clientSha256'],events=events,readings=readings))
    for key,frames in events.items():
        print(key,[(round(f['m'],2),f['near'],f['orange']) for f in frames])


if __name__=='__main__':
    if sys.argv[1]=='build':
        build(out)
    elif sys.argv[1]=='review':
        review(int(sys.argv[2]))
    else:
        capture(int(sys.argv[1]))
