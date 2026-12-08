"""Screen one existing LOD for the mine's service module, on the released desktop binary."""
import os
import shutil
import sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from candidate_review import game,observe_stop_request
from extraction_face import released
from launch_channel import folder,unpack
from north_drift import source_file,triangles,ue_basis,xyz
from site_checks import hits
from views import equipment
from Workflow.resource_budget import reserve

out=game.lab/'Automation/Evidence/CutFace616/service-lod'
key='belt_mine/reuse00'

def compare_mounted():
    first=out/'component-readback/phase-108.json'
    second=out/'mounted-component/phase-108.json'
    ids=[]
    for path,expected in [(first,3),(second,1)]:
        raw=game.read(path)['presentationMetrics']
        assert raw['passed']
        mine=next(s for s in raw['samples'] if s['file']=='mine-berth.png')
        row=next(x for x in mine['outer']['pieces'] if x['id']==key)
        assert row['visible'] and row['lod']==expected
        ids.append(dict(file=str(path),sha256=game.digest(path),forcedLOD=row['lod']))
    baseline=released/'terminal/shipping/720';test=out/'mounted-720'
    images=[]
    camera=[]
    for src in [baseline,test]:
        route=game.read(src/'phase-108.json')['presentationMetrics']
        assert route['passed'] and route['manualAndResume']
        s=route['samples'][-1];camera.append(s)
        assert s['file']=='berth-wide.png'
        images.append(Image.open(src/s['file']).convert('RGB'))
    a,b=camera
    assert a['siteCameraCm']==b['siteCameraCm'] and a['fov']==b['fov'] and a['exposure']==b['exposure']
    assert np.allclose(xyz(a['rotation']),xyz(b['rotation']),rtol=0,atol=.001)
    diff=np.abs(np.asarray(images[0],dtype=float)-np.asarray(images[1],dtype=float)).max(2)
    stats={}
    for name,(x,y,X,Y) in {'module':(543,82,722,247),'redTank':(654,160,725,236),'roof':(540,84,682,157)}.items():
        roi=diff[y:Y,x:X]
        stats[name]=dict(rect=[x,y,X,Y],changedOver6=int((roi>6).sum()),changedOver12=int((roi>12).sum()),pixelCount=roi.size)
    for suffix,box in [('full',(0,0,1280,720)),('located',(480,65,788,265))]:
        left,right=[im.crop(box) for im in images];w,h=left.size
        board=Image.new('RGB',(2*w,h+38),'#141a22');draw=ImageDraw.Draw(board)
        font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
        for i,(img,caption) in enumerate([(left,'现装 LOD2'),(right,'同版实拍 · LOD0')]):
            board.paste(img,(i*w,38));draw.text((i*w+9,3),caption,font=font,fill='#eae9e3')
        board.save(out/('verified-'+suffix+'.jpg'),quality=95,subsampling=0)
    game.write(out/'verified-comparison.json',dict(actualComponents=ids,regions=stats,
        sources=[dict(path=str(p/'berth-wide.png'),sha256=game.digest(p/'berth-wide.png')) for p in (baseline,test)],
        wrapper='同一 MAIN615 程序、固定泊位机位；最终照片用与组件回读 SHA 相同的装配容器。'))
    print(stats)

def mount_container():
    # Shipping IoStore did not use the bare assembly pak: its actual component was still forced to 3.
    # Use the already cooked, mountable patch container, with no instance of its spare mesh.
    prior=game.read(out/'component-readback/phase-108.json')['presentationMetrics']
    actual=[r for r in prior['samples'][1]['outer']['pieces'] if r['id']==key]
    assert len(actual)==1 and actual[0]['lod']==3
    bundle=out/'bundle-mounted';bundle.mkdir(exist_ok=True)
    src=out.parent/'bundle';hashes=game.read(src/'files.json')
    for suffix in ('.utoc','.ucas'):
        name='Cavern613_P'+suffix
        assert game.digest(src/name)==hashes[name]
        shutil.copy2(src/name,bundle/name)
    inp=out/'bundle/assembly.json';table=game.read(inp)
    assert next(r for r in table['pieces'] if r['id']==key)['forcedLod']==1
    assert not any('extraction616' in r['id'] for r in table['pieces'])
    response=bundle/'response.txt'
    response.write_text(f'"{inp}" "../../../WayfarerCandidate/Content/World428/Data/assembly.json"\n','utf-8')
    pak=bundle/'Cavern613_P.pak'
    game.run_tool([str(game.engine/'UnrealPak.exe'),str(pak),'-Create='+str(response),
        '-unattended','-NoCrashDialog','-notraceserver','-traceautostart=0'],game.host,'pack-mounted',out)
    game.write(bundle/'files.json',{p.name:game.digest(p) for p in bundle.glob('Cavern613_P.*')})

def native_lods():
    game.guard.idle(game.host)
    owner=game.read(out/'ownership.json')
    src=Path(owner['installedMesh']);dest=game.host/src.relative_to(game.lab)
    if not dest.exists():
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(src,dest)
    assert game.digest(dest)==game.digest(src)==owner['meshSHA']
    with reserve('texture'):
        game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
            '-script='+str(Path(__file__).with_name('service_lod_readback.py')),*game.guard.FLAGS],
            game.host,'native-readback',out,dict(os.environ,WF_CAVERN613_LAB=str(game.lab),WAYFARER_COMMANDLET='1'))

def prepare(scope_only=False):
    out.mkdir(parents=True,exist_ok=True)
    src=released/'assembly-candidate.json'
    assert game.digest(src)==game.digest(game.lab/'Content/World428/Data/assembly.json')
    table=game.read(src)
    row=next(p for p in table['pieces'] if p['id']==key)
    assert row['forcedLod']==3
    low=source_file(row); high=low.with_name(low.name.replace('LOD2','LOD0'))
    models=[unpack(f) for f in (low,high)]
    assert models[0]['names']==models[1]['names']
    labels=[]
    for line in (low.parent.parent/'obj'/(low.stem+'.obj')).read_text('utf-8').splitlines():
        if line.startswith('g '):group=line[2:].strip()
        if line.startswith('f '):labels.append(group)
    assert len(labels)==len(models[0]['indices'])
    native=game.lab/'Content'/(row['asset'][6:]+'.uasset')
    geom={}
    for piece in table['pieces']:
        if piece['site']!='belt_mine' or '/foundation' in piece['id']:continue
        name=piece['id'].split('belt_mine/')[-1]
        if name in ('006','007'):
            f=folder.parent/'rock-joint'/('Visual-'+piece['asset'].split('/')[-1]+'.json')
            geom[name]=np.asarray(game.read(f))/100
        else:geom[name]=triangles(piece,source_file(piece))
    geom['mother']=unpack(folder/'SM_W14_MotherRock.fbx')['tris'][:,:,[1,0,2]]/100
    geom['berth']=next(t for n,t,c in equipment() if n=='berth')
    cam=game.read(released/'terminal/shipping/720/phase-108.json')['presentationMetrics']['samples'][-1]
    eye=xyz(cam['siteCameraCm'])/100
    basis=ue_basis(xyz(cam['rotation']))@ue_basis(xyz(cam['siteRoot'].split('|')[1])).T
    focal=640/np.tan(np.deg2rad(cam['fov']/2))
    owners={}
    for x,y in [(685,201),(662,187),(626,117),(565,121),(590,154),(583,170),(612,232)]:
        ray=np.asarray([1.,(x+.5-640)/focal,-(y+.5-360)/focal])@basis
        depths=[]
        for name,t in geom.items():
            depth=hits(t,eye,ray)
            if len(depth):depths.append((min(depth)*np.linalg.norm(ray),name))
        distance,name=min(depths)
        owners[f'{x},{y}']=dict(owner=name,distanceM=round(float(distance),2))
        if name=='reuse00':
            groups=np.asarray(labels)
            by_group=[]
            for g in np.unique(groups):
                hit=hits(geom[name][groups==g],eye,ray)
                if len(hit):by_group.append((min(hit),str(g)))
            owners[f'{x},{y}']['sourceElement']=min(by_group)[1]
    assert [r['owner'] for r in owners.values()]==['reuse00']*6+['reuse03']
    game.write(out/'ownership.json',dict(id=key,installedMesh=str(native),meshSHA=game.digest(native),
        baselineImage=game.digest(released/'terminal/shipping/720/berth-wide.png'),rawPixelRays=owners,
        sourceLODs=[dict(path=str(f),sha256=game.digest(f),triangles=len(m['indices'])) for f,m in zip([low,high],models)],
        slotNames=models[0]['names']))
    if scope_only:return
    row['forcedLod']=1
    bundle=out/'bundle'; bundle.mkdir(exist_ok=True)
    assembly=bundle/'assembly.json'
    game.write(assembly,table)
    response=bundle/'response.txt'
    response.write_text(f'"{assembly}" "../../../WayfarerCandidate/Content/World428/Data/assembly.json"\n','utf-8')
    pak=bundle/'Service616_P.pak'
    game.run_tool([str(game.engine/'UnrealPak.exe'),str(pak),'-Create='+str(response),
        '-unattended','-NoCrashDialog','-notraceserver','-traceautostart=0'],game.host,'pack-assembly',out,dict(os.environ))
    game.write(bundle/'files.json',{pak.name:game.digest(pak)})


if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1] in ('scope','prepare'):prepare(scope_only=sys.argv[1]=='scope')
    elif sys.argv[1]=='native':native_lods()
    elif sys.argv[1]=='mount':mount_container()
    elif sys.argv[1]=='compare':compare_mounted()
    elif sys.argv[1] in ('mounted-observe','mounted-720','mounted-1080'):
        check=sys.argv[1]=='mounted-observe'
        game.capture('OuterRoute' if check else 'Cavern615',binary=Path(game.read(released/'normal/static.json')['exe']),
                     folder=out/('mounted-component' if check else sys.argv[1]),bundle_dir=out/'bundle-mounted',
                     height=1080 if sys.argv[1]=='mounted-1080' else 720,base_version=615)
    elif sys.argv[1]=='observe':
        game.capture('OuterRoute',binary=Path(game.read(released/'normal/static.json')['exe']),
                     folder=out/'component-readback',bundle_dir=out/'bundle',base_version=615)
    else:
        height=int(sys.argv[1]);binary=Path(game.read(released/'normal/static.json')['exe'])
        game.capture('Cavern615',binary=binary,folder=out/str(height),bundle_dir=out/'bundle',height=height,base_version=615)
