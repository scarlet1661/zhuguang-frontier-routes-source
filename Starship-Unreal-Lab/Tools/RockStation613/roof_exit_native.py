"""Cook the ladder extension privately, restore the editor host, then use stock Shipping."""
import os
from pathlib import Path
import shutil
import sys
import numpy as np
from PIL import Image
from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve

out = game.lab/'Automation/Evidence/BinBridge637/ladder-exit-rail'
old = game.lab/'Automation/Evidence/Access698/mine'


def bundle():
    spec=game.read(old/'input.json')
    src=Path(spec['obj']['path'])
    assert game.digest(src)==spec['obj']['sha256']
    original=src.read_text('ascii')
    offset=sum(line.startswith('v ') for line in original.splitlines())
    extra=(out/'bin011-exit-rails.obj').read_text('ascii').splitlines()
    combined=out/'ladder-and-rails.obj'
    lines=[('f '+' '.join(str(int(i)+offset) for i in line.split()[1:])) if line.startswith('f ') else line for line in extra]
    combined.write_text(original.rstrip()+'\n'+'\n'.join(lines)+'\n',encoding='ascii')
    slot=Path(spec['asset'][6:])
    host=game.host/'Content'/slot.with_suffix('.uasset')
    installed=game.lab/'Content'/slot.with_suffix('.uasset')
    baseline=game.digest(installed)
    assert host.stat().st_nlink==1 and game.digest(host)==baseline
    verts=np.array([[float(v) for v in line.split()[1:4]] for line in combined.read_text('ascii').splitlines() if line.startswith('v ')])
    bounds=[(op(verts,axis=0)*spec['scale']).tolist() for op in (np.min,np.max)]
    spec.update(obj=dict(path=str(combined),sha256=game.digest(combined)),hostBaselineSHA=baseline,
                counts=[4392+264],boundsCm=bounds)
    game.write(out/'input.json',spec)
    try:
        with reserve('texture',timeout=60):
            for phase in ('create','reopen'):
                game.guard.idle(game.host)
                game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                               '-script='+str(Path(__file__).with_name('bin_bridge_asset.py')),*game.guard.FLAGS],
                              game.host,phase,out,dict(os.environ,WF637_LAB=str(game.lab),WF637_PHASE=phase,
                              WF698_LADDER='mine',WF698_EXIT_RAILS='1',WAYFARER_COMMANDLET='1'))
        check=game.read(out/'reopen.json')
        assert check==game.read(out/'create.json') and check['counts']==[4392+264] and not check['collisionTriangles']
        assert np.allclose(check['boundsCm'],spec['boundsCm'],rtol=0,atol=.01)
        assert check['materials']==game.read(old/'reopen.json')['materials'] and check['objSHA']==game.digest(combined)
        shutil.copy2(host,out/host.name)
        game.write(out/'asset.json',check|dict(cookSinglePackageNoRefs=True))
        game.bundle(out,slot,'RoofExitRailCook',assets_only=True,container_name='RoofExitRail_7_P')
    finally:
        assert game.digest(installed)==baseline
        if game.digest(host)!=baseline:shutil.copy2(installed,host)
        assert game.digest(host)==baseline


def review(height):
    base=game.read(game.lab/'Automation/Evidence/DriftCut719/whole-motherrock/desktop-stock/baseline.json')
    ref=base['resolutions'][str(height)]['frames']['berth-wide.png']
    before=game.lab/ref['path']
    assert game.digest(before)==ref['sha256']
    dest=out/'shipping'/str(height)
    if not (dest/'phase-108.json').exists():
        game.capture('Cavern615',folder=dest,bundle_dir=out/'bundle',height=height,base_version=720,
                     seed=game.lab/'Automation/Evidence/BerthContact641/terminal/shipping/720/crew-seed.json')
    capture=game.read(dest/'captures.json')
    assert capture['clientSha256']==base['exeSHA']
    sample=next(s for s in capture['samples'] if s['file']=='berth-wide.png')
    assert all(sample[k]==ref['sample'][k] for k in ('exposure','siteRoot','fov','phase','external'))
    for k in ('siteCameraCm','rotation'):
        def values(s):return np.array([float(p.split('=')[1]) for p in s[k].split()])
        assert np.max(np.abs(values(sample)-values(ref['sample'])))<.01
    a,b=[np.asarray(Image.open(p).convert('RGB'),dtype=int) for p in (before,dest/'berth-wide.png')]
    box=np.array(game.read(out/'review.json')['visibleBox720'])*height/720
    x,y,r,t=box.round().astype(int)
    delta=np.abs(a-b).max(2)
    record=dict(frame=str(dest/'berth-wide.png'),sha256=game.digest(dest/'berth-wide.png'),reference=str(before),
                resolution=height,expectedRailRegion=[int(i) for i in (x,y,r,t)],changedOver12=int((delta[y:t+1,x:r+1]>12).sum()),
                clientSHA=capture['clientSha256'],completedReturn=game.read(dest/'phase-108.json')['presentationMetrics']['reason'])
    game.write(dest/'comparison.json',record)
    print(record,flush=True)


if __name__=='__main__':
    observe_stop_request()
    if not (out/'bundle/files.json').exists():bundle()
    for h in map(int,sys.argv[1:]):review(h)
