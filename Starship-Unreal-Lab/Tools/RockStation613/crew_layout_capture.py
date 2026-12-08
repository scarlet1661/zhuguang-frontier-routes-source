"""Check the one approved two-instance layout in an isolated MAIN624 Shipping copy."""
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from candidate_review import game, observe_stop_request
from desktop_capture import metrics
from mouth624_review import same_view
from mouth_review import board
from north_drift import xyz

ev=game.lab/'Automation/Evidence'
out=ev/'CrewLayout628'
bundle=out/'bundle'
baseline=ev/'Mouth624'

def prepare():
    table=out/'assembly-greybox.json'
    layout=game.read(out/'layout.json')
    src=game.lab/'Content/World428/Data/assembly.json'
    assert game.digest(src)==layout['sourceSHA']==game.read(baseline/'desktop-installation.json')['installedAssemblySHA']
    old,new=game.read(src),game.read(table)
    for r in old['pieces']:
        if r['id'] not in layout['changed']:continue
        other=layout['rows'][r['id'].split('/')[-1]]
        for k in ('locationUeCm','xAxisUe','yAxisUe','zAxisUe','boundsUeCm'):r[k]=other[k]
    assert old==new and set(layout['changed'])=={'belt_mine/reuse00','belt_mine/reuse03'}
    bundle.mkdir(exist_ok=True)
    # Same companion container as the verified single-instance LOD study.
    src=ev/'CutFace616/service-lod/bundle-mounted'
    for ext in ('utoc','ucas'):
        name='Cavern613_P.'+ext
        assert game.digest(src/name)==game.read(src/'files.json')[name]
        shutil.copyfile(src/name,bundle/name)
    response=bundle/'response.txt'
    response.write_text(f'"{table}" "../../../WayfarerCandidate/Content/World428/Data/assembly.json"\n','utf8')
    pak=bundle/'Cavern613_P.pak'
    game.run_tool([str(game.engine/'UnrealPak.exe'),str(pak),'-Create='+str(response),'-unattended','-NoCrashDialog','-notraceserver','-traceautostart=0'],game.host,'pack-layout',bundle)
    game.write(bundle/'files.json',{p.name:game.digest(p) for p in bundle.glob('Cavern613_P.*')})

def fly(h):
    folder=out/'shipping'/str(h)
    binary=Path(game.read(baseline/'normal/static.json')['exe'])
    assert game.digest(binary)==game.read(baseline/'desktop-installation.json')['executableSha256']
    game.capture('Cavern615',binary=binary,folder=folder,bundle_dir=bundle,height=h,base_version=624)
    compare(h)

def compare(h):
    folder=out/'shipping'/str(h)
    route=game.read(folder/'phase-108.json')['presentationMetrics']
    metrics(route)
    assert route['rimAtBerth'] and route['wallAtBerth']
    prior=baseline/f'terminal/shipping/{h}'
    for s,t in zip(game.read(prior/'phase-108.json')['presentationMetrics']['samples'],route['samples'],strict=True):
        same_view(s,t)
    name='berth-wide.png'
    before,after=prior/name,folder/name
    assert game.digest(before)==game.read(prior/'originals.json')[name] and game.digest(after)==game.read(folder/'captures.json')['images'][name]
    a,b=[Image.open(p).convert('RGB') for p in (before,after)]
    assert a.size==b.size==(h*16//9,h)
    box=tuple(round(p*h/720) for p in (260,68,888,248))
    board(a,b,box,'砾环泊位　｜　采面、破碎机与北平台','相同镜位与曝光　·　整幅与局部',
          out/f'泊位实拍-{h}.jpg',labels=('现装 MAIN624','值班舱东移 · 单版试排'))
    if h==720:
        approach='approach-near.png'
        with Image.open(prior/approach) as left, Image.open(folder/approach) as right:
            board(left,right,(490,76,747,205),'进港　｜　吊臂前方的值班舱','734 米普通航线　·　相同镜位与曝光',
                  out/'进港实拍-720.jpg',labels=('现装 MAIN624','值班舱东移 · 单版试排'))
    # North-platform pieces lie on the positive-Y side. Bound any ship attitude by
    # the sphere centred on the tracked body origin enclosing its navigation box.
    hull_radius=np.linalg.norm(np.maximum(np.abs(xyz(route['hullMin'])),np.abs(xyz(route['hullMax']))))
    near_edge=min(r['boundsUeCm'][0][1] for r in game.read(out/'layout.json')['rows'].values())
    clearance=(near_edge-max(xyz(t['body'])[1] for t in route['track'])-hull_radius)/100
    assert clearance>0
    game.write(folder/'comparison.json',dict(source=str(before),sourceSHA=game.digest(before),photo=str(after),sha256=game.digest(after),
        assemblySHA=game.digest(out/'assembly-greybox.json'),bundle=game.read(bundle/'files.json'),sameCamera=True,manualAndResume=True,
        sampledShipClearanceLowerBoundM=round(clearance,2),trackedShipPositions=len(route['track'])))

if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1]=='pack':prepare()
    elif sys.argv[1]=='compare':compare(int(sys.argv[2]))
    else:fly(int(sys.argv[1]))
