"""Photograph stock and candidate in the same Shipping process configuration."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
import release
from bridge_tread_shipping import base, candidate, game, normal, observe_stop_request, out, reserve, seed
from beacon_distance671 import build
from mouth624_review import same_view


def mounted_bundle():
    original=out/'bundle'
    if 'MineBridgeTread_7_P.pak' in game.read(original/'files.json'):
        assert 'assembly.json' not in (original/'pak.txt').read_text('utf8')
        return original
    # Preserve the first trial and reuse its cooked mesh without its manifest.
    folder=out/'mesh-mounted'
    folder.mkdir(exist_ok=True)
    if (folder/'files.json').exists(): return folder
    pkg=folder/'MineBridgeTread_7_P.pak'
    ue=game.engine/'UnrealPak.exe'
    cooked=game.lab/'Automation/Work/MineBridgeTreadArtCook/Windows'
    meta=cooked/'HostProject/Metadata'
    cmds=folder/'commands.txt'
    cmds.write_text(f'-Output="{pkg.with_suffix(".utoc")}" -ContainerName={pkg.stem} -ResponseFile="{original/"io.txt"}"\n',encoding='utf8')
    opts=['-unattended','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0']
    game.run_tool([str(ue),game.project,'-CreateGlobalContainer='+str(folder/'global.utoc'),'-CookedDirectory='+str(cooked),
        '-Commands='+str(cmds),'-ScriptObjects='+str(meta/'scriptobjects.bin'),'-PackageStoreManifest='+str(meta/'packagestore.manifest'),*opts],game.host,'container',folder)
    # Keep the release assembly and its loader/whitelist unchanged.
    mounts=(original/'pak.txt').read_text('utf8').splitlines()
    mounts=[line for line in mounts if 'WayfarerCandidate/Content/BridgeTreadArt/' in line]
    assert mounts and all('assembly.json' not in line for line in mounts)
    mesh_list=folder/'mesh.txt'
    mesh_list.write_text('\n'.join(mounts)+'\n',encoding='utf8')
    game.run_tool([str(ue),str(pkg),'-Create='+str(mesh_list),*opts],game.host,'pak',folder)
    game.write(folder/'files.json',{p.name:game.digest(p) for p in (pkg,pkg.with_suffix('.utoc'),pkg.with_suffix('.ucas'))})
    return folder


def observer():
    folder=out/'observer-mesh'
    folder.mkdir(exist_ok=True)
    key='WayfarerRuntime/Private/WayfarerCavern613Audit.inl'
    options=game.read(normal/'acceptance-plan.json')['options']
    overrides={k:game.lab/v for k,v in options.get('baseline_sources',{}).items()}
    expected=game.read(normal/'static.json')['sourceHashes'].copy()
    source=overrides.get(key,game.lab/'Plugins/WayfarerRuntime/Source'/key)
    assert game.digest(source)==expected[key]
    content=source.read_bytes()
    old=b'B->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles()==420'
    assert content.count(old)==1
    model=game.read(out/'asset.json')
    count=model['triangles']
    assert model['asset']==candidate and count==7000
    # Each run positively identifies its expected mesh *and* count. All original
    # collision, visibility, material, camera and voyage checks still run.
    def test(path,n):
        return '(B->GetStaticMesh()->GetPathName()==TEXT("'+path+'.'+path.rsplit('/',1)[1]+'") && '+old.decode().replace('==420','=='+str(n))+')'
    condition='(FParse::Param(FCommandLine::Get(),TEXT("BridgeTreadTrial")) ? '+test(candidate,count)+' : '+test(base,420)+')'
    at=b'auto* B=*Bridge;'
    assert content.count(at)==1
    hook=at+b'''
            if(FParse::Param(FCommandLine::Get(),TEXT("BridgeTreadTrial"))){
                auto* TreadMesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/BridgeTreadArt/SM_MineBridge_CassetteDeck.SM_MineBridge_CassetteDeck"));
                if(!TreadMesh || !B->SetStaticMesh(TreadMesh))return End(false,TEXT("isolated bridge deck not applied"));
            }'''
    observer_src=folder/source.name
    observer_src.write_bytes(content.replace(at,hook).replace(old,condition.encode()))
    overrides[key]=observer_src
    expected[key]=game.digest(observer_src)
    if not (folder/'build.json').exists():
        with reserve('build'): build(folder,722,isolated_sources=overrides)
    proof=game.read(folder/'build.json')
    assert proof['sourceHashes']==expected and proof['hostRestored']
    path=folder/proof['binary']
    assert game.digest(path)==proof['sha256']
    return path


def pair(height):
    from PIL import Image
    import numpy as np
    binary=observer()
    dirs=[]
    for trial in (False,True):
        folder=out/('candidate-mesh' if trial else 'stock')/str(height)
        if (folder/'authorization.json').exists():
            if '--resume-after-authorization' not in sys.argv:
                raise RuntimeError('Previous client stopped for a Windows authorization process; explicit resumption needed.')
            folder=folder.parent/(folder.name+'-resume1')
            if (folder/'authorization.json').exists():
                raise RuntimeError('Authorized resumption already stopped for a Windows authorization process.')
        if not (folder/'captures.json').exists():
            observe_stop_request()
            run=game.run_tool
            def with_flag(args,*rest,**kwargs):
                if trial and any(a=='-WayfarerCavern615' for a in args):
                    args=[*args,'-BridgeTreadTrial']
                return run(args,*rest,**kwargs)
            game.run_tool=with_flag
            try:
                game.capture('Cavern615',binary=binary,folder=folder,height=height,base_version=722,
                             base_content_only=not trial,bundle_dir=mounted_bundle() if trial else None,seed=seed)
            finally: game.run_tool=run
        dirs.append(folder)
    name='berth-wide.png'
    trace=[game.read(f/'captures.json') for f in dirs]
    samples=[next(s for s in t['samples'] if s['file']==name) for t in trace]
    same_view(*samples)
    old=game.read(game.lab/'Automation/Evidence/Notch713/normal/shipping/720/captures.json')
    same_view(next(s for s in old['samples'] if s['file']==name),samples[0])
    imgs=[]
    for folder,t in zip(dirs,trace):
        expected_binary=binary
        if folder==out/'stock/720' and t['clientSha256']!=game.digest(binary):
            first=out/'observer'
            previous=game.read(first/'build.json')
            # Previous stock shot used identical active code. The new branch
            # only executes with -BridgeTreadTrial, absent on both stock runs.
            source_path=Path('WayfarerCavern613Audit.inl')
            prior=(first/source_path).read_bytes()
            revised=(out/'observer-mesh'/source_path).read_bytes()
            b=revised.index(b'            if(FParse::Param(FCommandLine::Get(),TEXT("BridgeTreadTrial"))){')
            e=revised.index(b'            }',b)+len(b'            }')
            assert revised[:b-1]+revised[e:]==prior
            assert previous['sha256']==t['clientSha256']
            expected_binary=first/previous['binary']
        assert t['clientSha256']==game.digest(expected_binary) and game.digest(folder/name)==t['images'][name]
        phase=game.read(folder/'phase-108.json')
        m=phase['presentationMetrics']
        assert phase['passed'] and m['bridgeAtBerth'] and m['rimAtBerth'] and m['wallAtBerth']
        assert game.read(folder/'crew-seed.json')==game.read(seed)
        imgs.append(Image.open(folder/name).convert('RGB'))
    assert imgs[0].size==imgs[1].size==(height*16//9,height)
    box=tuple(round(k*height/720) for k in (400,376,906,609))
    crops=[im.crop(box) for im in imgs]
    board=Image.new('RGB',(crops[0].width*2+8,crops[0].height),(28,29,30))
    for i,im in enumerate(crops): board.paste(im,((im.width+8)*i,0))
    board.save(out/f'pair-{height}.png')
    diff=np.abs(np.array(imgs[0],dtype=np.int16)-np.array(imgs[1],dtype=np.int16)).max(2)
    x,y,X,Y=box
    ctrl=diff[round(305*height/720):round(349*height/720),round(150*height/720):round(480*height/720)]
    roi=diff[y:Y,x:X]
    game.write(out/f'pair-{height}.json',dict(camera=samples[0]['siteCameraCm'],rotation=samples[0]['rotation'],
               exposure=samples[0]['exposure'],fov=samples[0]['fov'],resolution=list(imgs[0].size),
               png=[t['images'][name] for t in trace],exe=[t['clientSha256'] for t in trace],sameCamera=True,
               bridgeCrop=box,bridgeCropPixelsOver8=int((roi>8).sum()),controlPixelsOver8=int((ctrl>8).sum())))


if __name__=='__main__':
    observe_stop_request()
    for h in (720,1080): pair(h)
