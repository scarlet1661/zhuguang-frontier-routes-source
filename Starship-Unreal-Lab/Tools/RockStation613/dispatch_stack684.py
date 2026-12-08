"""Check an existing six-metre freight container as a scale reference on the loader deck."""
import itertools
import shutil
import sys
from pathlib import Path

import numpy as np
from candidate_review import game, observe_stop_request
from desktop_capture import metrics
from greybox import overlaps
from mouth624_review import same_view
from site_checks import hits
from transfer659_sight import site
from beacon664_compare import xyz
from beacon664_compare import ue_basis
from PIL import Image, ImageDraw, ImageFont

ev = game.lab/'Automation/Evidence'
out = ev/'Dispatch684'
base = ev/'Foreground665'
bundle = out/'bundle'


def prepare():
    packed = game.read(base/'normal/packaged-world/review.json')['actual']
    src = Path(packed['path'])
    assert game.digest(src) == packed['sha256']
    table = game.read(src)
    rows = {r['id']:r for r in table['pieces']}
    box = rows['outer_hub/012']
    local = np.array(box['boundsUeCm']) - box['locationUeCm']
    assert local.tolist() == [[-302,-127,0],[302,127,260]]
    scene, _, _ = site()
    deck = scene['009']
    release = base/'terminal/shipping/720'
    route = game.read(release/'phase-108.json')['presentationMetrics']
    half = np.maximum(abs(xyz(route['hullMin'])),abs(xyz(route['hullMax'])))
    radius = np.linalg.norm(half)/100
    positions = np.array([xyz(p['body'])/100 for p in route['track']])
    records = []
    for n,(x,y,level) in enumerate([(-24,63.5,0),(-24,63.5,1),(-15,63.5,0)]):
        floor = []
        for dx,dy in itertools.product((-3.02,3.02),(-1.27,1.27)):
            distance = hits(deck,np.array([x+dx,y+dy,10.]),np.array([0.,0.,-1.])).min()
            floor.append(10.-float(distance))
        assert np.allclose(floor,[-2.05]*4,atol=.001)
        location = np.array([x*100,y*100,-205+260*level])
        bounds = (local + location)/100
        low, high = bounds.copy()
        clear_from_pad = low[1] - 60
        assert clear_from_pad > 2
        clearance = np.linalg.norm(np.maximum(np.maximum(low-positions,positions-high),0),axis=1).min()-radius
        assert clearance > 10
        low[2] += .001
        crossing = [k for k,t in scene.items() if overlaps(t,[low,high])]
        assert not crossing,crossing
        row = dict(box, site='belt_mine', id=f'belt_mine/dispatch684/{n}',
                   locationUeCm=location.tolist(),boundsUeCm=(local+location).tolist())
        table['pieces'].append(row)
        records.append(dict(row=row,deckAtFourCornersM=floor,berthEdgeClearanceM=clear_from_pad,
                            sampledKestrelSphereClearanceM=round(float(clearance),3)))
    table['instances']=len(table['pieces'])
    bundle.mkdir(parents=True,exist_ok=True)
    assembly=bundle/'assembly.json'
    game.write(assembly,table)
    game.write(out/'layout.json',dict(baseline=packed['sha256'],added=records,
        scope='Existing containers at original scale. Collision enabled only in the isolated host. Recorded Kestrel samples, no claim for other vessels or cargo routes.'))
    response=bundle/'response.txt'
    response.write_text(f'"{assembly}" "../../../WayfarerCandidate/Content/World428/Data/assembly.json"\n',encoding='utf8')
    # The ordinary IoStore client uses the same verified companion pair as MAIN628.
    previous=ev/'CutFace616/service-lod/bundle-mounted'
    for ext in ('utoc','ucas'):
        name='Cavern613_P.'+ext
        assert game.digest(previous/name)==game.read(previous/'files.json')[name]
        shutil.copyfile(previous/name,bundle/name)
    pak=bundle/'Cavern613_P.pak'
    game.run_tool([str(game.engine/'UnrealPak.exe'),str(pak),'-Create='+str(response),'-unattended',
                   '-NoCrashDialog','-notraceserver','-traceautostart=0'],game.host,'pack-layout',bundle)
    game.write(bundle/'files.json',{p.name:game.digest(p) for p in bundle.glob('Cavern613_P.*')})


def capture(height):
    release=game.read(base/'normal/static.json')
    binary=Path(release['exe'])
    assert game.digest(binary)==release['hashes'][game.exe.as_posix()]
    folder=out/'shipping'/str(height)
    game.capture('Cavern615',binary=binary,folder=folder,bundle_dir=bundle,height=height,base_version=665)
    def samples(p):
        route=game.read(p/'phase-108.json')['presentationMetrics']
        metrics(route)
        return route['samples']
    baseline=base/f'terminal/shipping/{height}'
    images={}
    for old,new in zip(samples(baseline),samples(folder),strict=True):
        same_view(old,new)
        name=new['file']
        images[name]=[game.digest(baseline/name),game.digest(folder/name)]
    game.write(folder/'comparison.json',dict(samePoseAndExposure=True,images=images))


def compare(height):
    folder=out/'shipping'/str(height)
    refs=game.read(folder/'comparison.json')['images']
    layout=game.read(out/'layout.json')
    shots=game.read(folder/'phase-108.json')['presentationMetrics']['samples']
    details={}
    for shot in shots:
        name=shot['file']
        paths=[base/f'terminal/shipping/{height}'/name, folder/name]
        assert [game.digest(p) for p in paths]==refs[name]
        before,after=[Image.open(p).convert('RGB') for p in paths]
        w,h=before.size
        eye=xyz(shot['siteCameraCm'])
        axes=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
        f=w*.5/np.tan(np.deg2rad(shot['fov']/2))
        mask=Image.new('1',(w,h))
        draw=ImageDraw.Draw(mask)
        for item in layout['added']:
            lo,hi=item['row']['boundsUeCm']
            v=np.array(list(itertools.product(*zip(lo,hi))))
            t=(v-eye)@axes.T
            assert t[:,0].min()>0
            uv=np.array([w/2,h/2])+f*t[:,1:]*[1,-1]/t[:,:1]
            for face in ((0,1,3,2),(4,5,7,6),(0,1,5,4),(2,3,7,6),(0,2,6,4),(1,3,7,5)):
                draw.polygon([tuple(uv[i]) for i in face],fill=1)
        delta=np.max(abs(np.asarray(before,dtype=int)-np.asarray(after,dtype=int)),axis=2)
        selected=np.asarray(mask,dtype=bool)
        details[name]=dict(boxPixels=int(selected.sum()),changedAbove12WithinBoxes=int(np.sum(selected & (delta>12))),box=mask.getbbox())
        if name!='berth-wide.png':continue
        l,t,r,b=mask.getbbox()
        crop=(max(0,l-75),max(0,t-50),min(w,r+70),min(h,b+35))
        panels=[im.crop(crop) for im in (before,after)]
        pw,ph=panels[0].size
        board=Image.new('RGB',(2*pw+12,ph+36),'#182024')
        pen=ImageDraw.Draw(board)
        font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
        for i,(pic,label) in enumerate(zip(panels,('现装北侧装运甲板',layout.get('label','隔离试摆 · 原比例货箱')))):
            x=4+i*(pw+4)
            board.paste(pic,(x,30)); pen.text((x,4),label,fill='white',font=font)
        board.save(folder/'berth-comparison.png')
    game.write(folder/'readback.json',details)
    print(details)


if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1]=='prepare':
        prepare()
    elif sys.argv[1]=='compare':
        compare(int(sys.argv[2]))
    else:
        capture(int(sys.argv[1]))
