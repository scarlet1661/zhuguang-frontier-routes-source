"""One private lighting comparison, using the admitted MAIN706 mesh and existing unlit frames."""
import hashlib
import json
import sys
from pathlib import Path

lab = Path(__file__).resolve().parents[2]
base = lab / 'Automation/Evidence/Bench706/candidate'
out = base.parent / 'worklight'
source_name = 'WayfarerRuntime/Private/WayfarerOuterArt.cpp'


def read(path):
    return json.loads(path.read_bytes())


def build_trial():
    from beacon_distance671 import build
    sys.path.insert(0, str(lab / 'Tools'))
    from Build516 import benchmark
    from Workflow.resource_budget import reserve
    guard = benchmark.g.guard
    out.mkdir(parents=True, exist_ok=True)
    guard.require_no_authorization(guard.processes(), out/'build-authorization.json', 0)
    hashes = read(base/'build.json')['sourceHashes']
    raw = (base/'source/WayfarerOuterArt.cpp').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == hashes[source_name]
    source = out/'WayfarerOuterArt.cpp'
    line = b'        ServiceLamp({3000,7300,3345}'
    assert raw.count(line) == 1
    call = b'        ServiceLamp({-4380,11960,350},{-4600,12170,55},480,850,19,29,{1.f,.94f,.85f});'
    source.write_bytes(raw.replace(line, call + (b'\r\n' if b'\r\n' in raw else b'\n') + line))
    current = benchmark.release.playable.candidate.hashes(lab)
    assert {k:v for k,v in current.items() if k!=source_name} == {k:v for k,v in hashes.items() if k!=source_name}
    with reserve('build'):
        build(out, 701, isolated_sources={source_name:source})
    assert read(out/'build.json')['sourceHashes'] == {**hashes, source_name:hashlib.sha256(source.read_bytes()).hexdigest()}


def capture(h):
    from candidate_review import game, observe_stop_request
    observe_stop_request()
    record = read(out/'build.json')
    exe = out/record['binary']
    assert record['hostRestored'] and game.digest(exe) == record['sha256']
    folder = out/'shipping'/str(h)
    game.capture('Cavern615', binary=exe, folder=folder, height=h, bundle_dir=base/'bundle', base_version=701)
    assert read(folder/'captures.json')['clientSha256'] == record['sha256']


def compare(h):
    import numpy as np
    from PIL import Image,ImageDraw,ImageFont
    from bench706_review import family, first_hits, ue_basis, xyz, game
    trial = np.load(family/'candidate-bench-chute-p0/data/mesh-site.npz')
    folder = out/'shipping'/str(h)
    folders = [base/'shipping'/str(h), folder]
    images, samples, digests = [], [], []
    for root in folders:
        cap = read(root/'captures.json')
        sample = next(s for s in cap['samples'] if s['file']=='berth-wide.png')
        samples.append(sample)
        path = root/'berth-wide.png'
        digests.append(game.digest(path))
        assert cap['images'][path.name] == digests[-1]
        with Image.open(path) as im:
            images.append(im.convert('RGB'))
    assert all(samples[0][k]==samples[1][k] for k in ('camera','rotation','siteRoot','siteCameraCm','fov','external','phase','exposure'))
    box = tuple(round(v*h/720) for v in (334,166,434,264))
    eye = xyz(sample['siteCameraCm'])/100
    axes = ue_basis(xyz(sample['rotation']))@ue_basis(xyz(sample['siteRoot'].split('|')[1])).T
    focal = h*8/9/np.tan(np.deg2rad(sample['fov']/2))
    _,owner,ix = first_hits({'chute':trial['NEW']},eye,axes,focal,np.arange(box[0],box[2])+.5,np.arange(box[1],box[3])+.5,h)
    crops = [im.crop(box) for im in images]
    luma = [np.asarray(im)@np.array([.2126,.7152,.0722]) for im in crops]
    parts = {}
    for name in ('chuteFloor','chuteWall','oreChute','oreStream','heap','binWall','binRim'):
        mask = (owner==0)&(trial['GRP'][ix]==name)
        parts[name] = dict(projected=int(mask.sum()),medianLuma=[round(float(np.median(l[mask])),1) for l in luma])
    full = [np.asarray(im,dtype=np.int16) for im in images]
    changed = np.abs(full[0]-full[1]).max(2)>8
    rgbDelta = np.abs(np.asarray(crops[0],dtype=np.int16)-np.asarray(crops[1],dtype=np.int16)).max(2)
    def rect_count(rect):
        left,top,right,bottom = (round(v*h/720) for v in rect)
        return int(changed[top:bottom,left:right].sum())
    # Independent control patches on the ship and on deck well outside the 8.5 m radius.
    control = {name:rect_count(rect) for name,rect in {
        'ship':(608,361,652,370),'berthDeck':(350,374,450,422)}.items()}
    # Include the immediate surroundings at native pixel scale so the reader retains the berth context.
    detail_box = tuple(round(v*h/720) for v in (290,132,488,307))
    detail = [im.crop(detail_box) for im in images]
    w,t = detail[0].size
    board=Image.new('RGB',(2*w+8,t+26),'#131519')
    pen=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
    for i,pic in enumerate(detail):
        board.paste(pic,(i*(w+8),26))
        pen.text((i*(w+8)+5,2),('原照明','增加一盏作业灯')[i],font=font,fill='white')
    board.save(folder/'light-pair.png')
    game.write(folder/'light-comparison.json',dict(sha256=digests,sameViewAndExposure=True,parts=parts,controlPixelsDeltaAbove8=control,
        crop=box, cropMaxChannelDelta=int(rgbDelta.max()), cropPixelsOver8=int((rgbDelta>8).sum())))
    print(h,parts)


if __name__ == '__main__':
    if sys.argv[1] == 'build':
        build_trial()
    elif sys.argv[1] in ('720','1080'):
        capture(int(sys.argv[1]))
    elif sys.argv[1]=='compare':
        compare(int(sys.argv[2]))
