"""Build the selected R2 composition as one isolated, static, collision-free study."""
import json
import os
import sys
from pathlib import Path

lab=Path(__file__).resolve().parents[2]
out=lab/'Automation/Evidence/Feeder711'
family=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1'
package=family/'composite-north-wall-feeder-r2'
asset='/Game/World428/Feeder711/SM_NorthWallFeeder'
piece='belt_mine/feeder711'


def build_client():
    from beacon_distance671 import build
    sys.path.insert(0,str(lab/'Tools'))
    from Build516 import benchmark
    from Workflow.resource_budget import reserve
    key='WayfarerRuntime/Private/WayfarerOuterArt.cpp'
    source=(lab/'Plugins/WayfarerRuntime/Source'/key).read_text('utf8')
    anchor='P.VisualOnly=PadSupport||'
    assert source.count(anchor)==1
    branch=out/'WayfarerOuterArt.cpp'
    branch.write_text(source.replace(anchor,
        f'const bool Feeder=P.Id==TEXT("{piece}") && P.Site==TEXT("belt_mine") && Path==TEXT("{asset}") && P.Lod==1;\n        P.VisualOnly=Feeder||PadSupport||'),'utf8')
    assert not (out/'build.json').exists()
    benchmark.g.guard.require_no_authorization(benchmark.g.guard.processes(),out/'build-authorization.json',0)
    with reserve('build'):
        build(out,701,isolated_sources={key:branch})
    file=out/'build.json'
    info=json.loads(file.read_bytes())
    info.update(testOnly=True,ordinarySources=False,desktopEligible=False)
    file.write_text(json.dumps(info,indent=2),'utf8')


def prepare(game):
    import numpy as np
    hand=game.read(family/'handoff-main711-r2-feeder-composite.json')['deliver']
    sums=package/'SHA256SUMS.txt'
    assert game.digest(sums)==hand['sha256sums']=='7d784cee29006bc925456450da0d772fa365d4b7afe5db66486803b90b242478'
    seen={sums}
    for line in sums.read_text('utf-8-sig').splitlines():
        sha,name=line.split(maxsplit=1)
        path=(package/name).resolve()
        assert path.is_relative_to(package) and path not in seen and game.digest(path)==sha
        seen.add(path)
    assert seen=={p for p in package.rglob('*') if p.is_file()} and len(seen)==hand['files']
    with np.load(package/'data/proxy-mesh.npz',allow_pickle=False) as model:
        triangles=model['NEW']; names=model['GRP']
    drum=triangles[names=='drum'].reshape(24,4,3,3)
    # The 2D proxy jumps between tip and root radii without joining the radial faces.
    additions=[]
    for current,following in zip(drum,np.roll(drum,-1,axis=0)):
        left,right=current[0,1],current[0,2]
        new_left,new_right=following[0,0],following[1,2]
        assert np.linalg.norm(left-new_left)>.01
        additions.extend([[right,left,new_left],[right,new_left,new_right]])
    triangles=np.concatenate((triangles,additions))
    names=[*names,*(['drum']*len(additions))]
    slots={'drum':0,'hopper':0,'binWall':0,'lip':0,'frame':1,'boom':1,'hub':1,'belt':1,'truss':1,'ore':2,'stream':2,'rim':3}
    assert set(slots)==set(names) and np.isfinite(triangles).all()
    lines=[]; prev=None
    for i,(tri,name) in enumerate(zip(triangles,names,strict=True)):
        assert np.linalg.norm(np.cross(tri[1]-tri[0],tri[2]-tri[0]))>1e-10
        if name!=prev:
            lines.append('g '+name); prev=name
        lines.extend('v %.8f %.8f %.8f'%tuple(v) for v in tri)
        lines.append('f %d %d %d'%(3*i+1,3*i+2,3*i+3))
    obj=out/'north-wall-feeder.obj'
    obj.write_text('\n'.join(lines)+'\n','ascii')
    mats=game.read(lab/'Automation/Evidence/Bench706/candidate/admission.json')['materialPaths']
    mats.append('/Game/Wayfarer/Materials/Instances/MI_mat_0242')
    game.write(out/'input.json',dict(asset=asset,obj=dict(path=str(obj),sha256=game.digest(obj)),
        scale=100,groups=slots,materials=mats,slots=['Shell','Frame','Ore','Rim'],
        manifestSHA=hand['sha256sums'],inputFaces=len(names)-len(additions),drumClosure=len(additions),
        counts=[sum(slots[n]==i for n in names) for i in range(4)],
        boundsCm=(np.stack([triangles.min((0,1)),triangles.max((0,1))])*100).tolist()))


def native(game):
    from Workflow.resource_budget import reserve
    inp=game.read(out/'input.json')
    for phase in ('create','reopen'):
        if (out/(phase+'.json')).exists():continue
        game.guard.idle(game.host)
        script=Path(__file__).with_name('bin_bridge_asset.py')
        with reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(script),*game.guard.FLAGS],
                game.host,phase,out,dict(os.environ,WF637_LAB=str(lab),WF637_PHASE=phase,WF711_FEEDER='1',WAYFARER_COMMANDLET='1'))
    info=game.read(out/'reopen.json')
    assert info==game.read(out/'create.json') and info['counts']==inp['counts'] and info['objSHA']==inp['obj']['sha256']
    import numpy as np
    np.testing.assert_allclose(info['boundsCm'],inp['boundsCm'],rtol=0,atol=.01)
    game.write(out/'asset.json',info)
    old=game.read(lab/'Automation/Evidence/YardBoom701/normal-r2/packaged-world/review.json')['actual']
    assert game.digest(Path(old['path']))==old['sha256']
    table=game.read(Path(old['path']))
    assert not any(r['id']==piece for r in table['pieces'])
    table['pieces'].append(dict(id=piece,site='belt_mine',asset=asset,forcedLod=1,scale=1,locationUeCm=[0,0,0],
        xAxisUe=[0,-1,0],yAxisUe=[1,0,0],zAxisUe=[0,0,1],boundsUeCm=info['boundsCm']))
    table['instances']+=1
    game.write(out/'assembly-candidate.json',table)


def compare_berth(game):
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np
    report={}
    build=game.read(out/'build.json')
    board=Image.new('RGB',(672,266),(25,28,30))
    pen=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
    for h in (720,1080):
        baseline=lab/f'Automation/Evidence/Bench706/baseline/{h}'
        trial=out/str(h)
        before,after=[game.read(p/'captures.json') for p in (baseline,trial)]
        assert after['clientSha256']==build['sha256'] and after['testOnly']
        filename='berth-wide.png'
        rows=[next(s for s in r['samples'] if s['file']==filename) for r in (before,after)]
        assert all(rows[0][k]==rows[1][k] for k in ('siteCameraCm','rotation','siteRoot','phase','fov','exposure'))
        images=[]
        for folder,r in ((baseline,before),(trial,after)):
            assert game.digest(folder/filename)==r['images'][filename]
            with Image.open(folder/filename) as image:
                assert image.size==(h*16//9,h)
                images.append(np.array(image.convert('RGB'),dtype=np.int16))
        diff=np.abs(images[0]-images[1]).max(axis=2)
        measurements={}
        for name,box in dict(machine=(754,158,865,214),drum=(758,172,777,193),discharge=(841,178,854,196),rockControl=(862,163,903,210)).items():
            x,y,X,Y=[round(v*h/720) for v in box]
            area=diff[y:Y,x:X]
            measurements[name]=dict(rect=[x,y,X,Y],pixels=area.size,deltaOver6=int((area>6).sum()),peak=int(area.max()))
        report[h]=dict(sha256=after['images'][filename],baseline=before['images'][filename],sameCameraAndExposure=True,measurements=measurements)
        x,y,X,Y=[round(v*h/720) for v in (710,135,917,214)]
        row=0 if h==720 else 108
        for i,label in enumerate(('原泊位','隔离灰模')):
            col=8+332*i
            pen.text((col,row+1),f'{h}p　{label}　原大裁切',font=font,fill='white')
            board.paste(Image.fromarray(images[i][y:Y,x:X].astype(np.uint8)),(col,row+25))
    board.save(out/'berth-crops.png')
    game.write(out/'berth-comparison.json',report)


def check_quantum(game,build):
    previous=game.read(lab/'Automation/Evidence/QuantumLayers711/normal/build.json')
    sources=build['sourceHashes']
    hud='WayfarerRuntime/Private/WayfarerClientHUD.cpp'
    assert sources[hud]==previous['sourceHashes'][hud]
    for name in ('WayfarerRuntime/Private/WayfarerFlightVisuals.cpp','WayfarerRuntime/Public/WayfarerFlightVisuals.h'):
        assert sources[name]==game.digest(lab/'Plugins/WayfarerRuntime/Source'/name)
    receipt=game.read(out/'hud-720/captures.json')
    assert receipt['clientSha256']==build['sha256']
    old=game.read(lab/'Automation/Evidence/QuantumLayers711/720/captures.json')
    shots=[]
    for current,prior in zip(receipt['samples'],old['samples'],strict=True):
        assert all(current[k]==prior[k] for k in ('file','phase','quantumPhase','external','seated','fov'))
        path=out/'hud-720'/current['file']
        assert receipt['images'][path.name]==game.digest(path)
        shots.append(dict(file=path.name,sha256=receipt['images'][path.name],visibleLayers=current['fx']['fxVisible']))
    game.write(out/'hud-720/review.json',dict(normalArrival=True,clientSha256=build['sha256'],hudSHA=sources[hud],
        images=shots,parameterWriteCountsSource='Gemini 07 isolated source replay',timingMeasured=False))


if __name__=='__main__':
    action=sys.argv[1]; out.mkdir(exist_ok=True)
    if action=='build':
        build_client()
    else:
        from candidate_review import game,observe_stop_request
        observe_stop_request()
        if action=='prepare':prepare(game)
        elif action=='native':native(game)
        elif action=='cook':game.bundle(out,Path(asset[6:]),'Feeder711Cook',assembly=game.read(out/'assembly-candidate.json'))
        elif action=='review':compare_berth(game)
        elif action in ('720','1080','quantum'):
            info=game.read(out/'build.json'); binary=out/info['binary']
            assert info['testOnly'] and game.digest(binary)==info['sha256']
            if action=='quantum':
                game.capture('QuantumOnly542',folder=out/'hud-720',binary=binary,height=720,base_version=701,
                    base_content_only=True,seed=lab/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json')
                check_quantum(game,info)
            else:
                game.capture('Cavern615',folder=out/action,bundle_dir=out/'bundle',binary=binary,height=int(action),base_version=701)
        else:raise ValueError(action)
