"""Inspect the two discharge cones in an isolated copy of the released cavern."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from candidate_review import game, observe_stop_request
from crew_module_review import import_and_reopen
from desktop_capture import metrics
from launch_channel import unpack
from mouth624_review import same_view
from mouth_review import board

out=game.lab/'Automation/Evidence/Crusher631/native-slot'
baseline=out.parents[1]/'Mouth624'
family=game.lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1'
asset='/Game/World428/Connections577/Meshes/Crusher631/SM_W04_Mine_Crusher'
original='/Game/World428/Connections577/Meshes/SM_W04_Mine_Crusher'
revision = '--p1' in sys.argv
if revision:
    out = out.with_name('brace-p1')
    asset = asset.replace('/Crusher631/', '/Crusher635/')

def prepare():
    h=game.read(family/('handoff-main635-crusher-silos-p1.json' if revision else 'handoff-main631-crusher-silos.json'))
    deliver=h['deliver']
    package=game.lab.parent/deliver['package']
    manifest=package/'SHA256SUMS.txt'
    expected = 'ed69d9ed49f5db19085b0695197551edabf249e652237d843edf0637a3c40713' if revision else '4695a0ffba1a2fb0f6d9cf3f962b2bf1a057429ecd8e7a2987817eb2f9eb21c0'
    assert game.digest(manifest)==deliver['sha256sums']==expected
    assert game.digest(game.lab.parent/h['contract']['path']).startswith(h['contract']['sha256Prefix'])
    files={manifest}
    for row in manifest.read_text('utf-8-sig').splitlines():
        sha,name=row.split(maxsplit=1)
        path=(package/name.lstrip('*')).resolve()
        assert path.is_relative_to(package) and path not in files and game.digest(path)==sha
        files.add(path)
    assert files=={p for p in package.rglob('*') if p.is_file()} and len(files)==deliver['files']
    fbx=package/deliver['fbx']['path']
    if revision:
        src=game.lab.parent/deliver['previous']['package']/deliver['fbx']['path']
        assert game.digest(src)==deliver['previous']['fbx']
    else:
        src=game.lab.parent/deliver['source']['path']
        assert game.digest(src)==deliver['source']['sha256']
    assert game.digest(fbx)==deliver['fbx']['sha256']
    old,new=unpack(src),unpack(fbx)
    assert old['names']==new['names']==['MI_W04_GreyStructure','MI_W04_GreyDark']
    assert len(old['slots'])==(1164 if revision else 972) and len(new['slots'])==1164
    if revision:
        assert np.array_equal(old['slots'],new['slots'])
    assert all(np.array_equal(op(old['vertices'],axis=0),op(new['vertices'],axis=0)) for op in (np.min,np.max))
    live=game.lab/'Content/World428/Data/assembly.json'
    assert game.digest(live)==game.read(baseline/'desktop-installation.json')['installedAssemblySHA']
    table=game.read(live)
    row,=[r for r in table['pieces'] if r['id']=='belt_mine/002']
    assert row['visualAsset']==original and row['asset']=='/Game/World428/Placed/SM_W04_Mine_Crusher' and row['forcedLod']==1
    row['visualAsset']=asset
    out.mkdir(exist_ok=True)
    game.write(out/'admission.json',dict(asset=asset,original=original,query=row['asset'],slots=new['names'],counts=np.bincount(new['slots']).tolist(),
        fbx=str(fbx),fbxSHA=game.digest(fbx),manifestSHA=game.digest(manifest),files=len(files),baselineAssemblySHA=game.digest(live)))
    game.guard.idle(game.host)
    import_and_reopen(out)
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(asset[6:]),'Crusher635Cook' if revision else 'Crusher631Cook',assembly=table)
    assert game.read(out/'bundle/assembly.json')==table

def capture(h):
    source=game.read(baseline/'normal/static.json')
    binary=Path(source['exe'])
    assert game.digest(binary)==game.read(baseline/'desktop-installation.json')['executableSha256']
    folder=out/'shipping'/str(h)
    game.capture('Cavern615',binary=binary,folder=folder,bundle_dir=out/'bundle',height=h,base_version=624)
    compare(h)

def compare(h):
    folder=out/'shipping'/str(h)
    prior=baseline/f'terminal/shipping/{h}'
    a,b=[game.read(p/'phase-108.json')['presentationMetrics'] for p in (prior,folder)]
    metrics(b)
    assert b['rimAtBerth'] and b['wallAtBerth']
    records=[]
    for left,right in zip(a['samples'],b['samples'],strict=True):
        same_view(left,right)
        name=right['file']
        if name not in ('approach-near.png','berth-wide.png'):
            continue
        before,after=prior/name,folder/name
        assert game.digest(before)==game.read(prior/'originals.json')[name] and game.digest(after)==game.read(folder/'captures.json')['images'][name]
        images=[Image.open(p).convert('RGB') for p in (before,after)]
        assert all(im.size==(h*16//9,h) for im in images)
        near=name.startswith('approach')
        box=tuple(round(x*h/720) for x in ((574,139,656,206) if near else (40,162,419,303)))
        board(*images,box,'734 米进港' if near else '泊位回望','同机位同曝光　·　下排放大仓底',out/f'{after.stem}-{h}.jpg',labels=('现装','卸料锥与斜撑'))
        records.append(dict(path=str(after),sha256=game.digest(after),baseline=str(before),baselineSHA=game.digest(before)))
    game.write(folder/'comparison.json',records)

if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1]=='prepare':prepare()
    elif sys.argv[1]=='compare':compare(int(sys.argv[2]))
    else:capture(int(sys.argv[1]))
