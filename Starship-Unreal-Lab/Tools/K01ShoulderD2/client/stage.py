"""Import a private D2 in an isolated asset host and photograph it with the 828 camera."""
import json
import os
from contextlib import contextmanager, nullcontext
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
EV = LAB / 'Automation/Evidence'
ROOT = EV / 'K01ShoulderD2Client'
OUT = ROOT
PREV = EV / 'K01FacetedShell828'
BASE = PREV / 'final/photography'
FOLDER = '/Game/K01ShoulderD2'
PARENT = '/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior'
ORIGINAL = '/Game/Exterior408/Materials/MI_K01Port'
MODELS = ['part_02478', 'part_02479']
STYLES = ['Cheek', 'Liner']
GEOMETRY = HERE.parent/'geometry'/os.environ.get('WF_K01_D2_REVISION','r2')
GRAPHITE = GEOMETRY.name in ('graphite-hem', 'graphite-hem-wide')


def mounts():
    return [FOLDER + '/Meshes/' + n for n in MODELS] + [FOLDER + '/Materials/MI_K01_D2_' + s for s in STYLES] + [
        FOLDER + '/Textures/T_K01_D2_' + s + '_' + t for s in STYLES for t in ('BC','N','ORM')]


def source():
    frame = (PREV/'photography/observer/WayfarerAssets382Audit.inl').read_text('utf8')
    begin = frame.index('    if (FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))) {')
    end = frame.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))){', begin)
    snippet = frame[begin:end]
    marker='        const bool Close=Step==1;'
    apply = '''        static bool ShoulderPreviewApplied=false;
        if (!ShoulderPreviewApplied) {
            int Replaced=0;
            for (const auto* Id : {TEXT("part_02478"),TEXT("part_02479")}) {
                auto* Candidate=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/K01ShoulderD2/Meshes/%s.%s"),Id,Id));
                if (!Need(Candidate&&Candidate->GetStaticMaterials().Num()==4,TEXT("verified four-slot private shoulder")))return Result(false);
                for (TActorIterator<AActor> It(R.GetWorld());It;++It) if(It->ActorHasTag(FName(Id))) {
                    auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());
                    if(!Need(C&&C->GetStaticMesh()&&C->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/Exterior4"))&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision,TEXT("current Kestrel visual shoulder")))return Result(false);
                    C->SetStaticMesh(Candidate);C->OverrideMaterials.Empty();C->MarkRenderStateDirty();++Replaced;
                }
            }
            if(!Need(Replaced==2,TEXT("only the two shoulder presentation meshes replaced")))return Result(false);
            ShoulderPreviewApplied=true;
        }
'''
    assert snippet.count(marker)==1
    return snippet.replace(marker,apply+marker).replace('TEXT("part_02488")}','TEXT("part_02488"),TEXT("part_02478"),TEXT("part_02479")}')


def capture(game, exterior, packet, exe):
    names = ['stern-whole.png','stern-shoulder-roof.png']
    continuous = GEOMETRY.name in ('continuous','continuous-flush')
    if GEOMETRY.name == 'graphite-hem-wide':
        baseline_dir = ROOT/'53572e7dac61/shipping/1080'
    elif GRAPHITE:
        baseline_dir = ROOT/'2a09e75bff71/shipping/1080'
    else:
        baseline_dir = ROOT/'da833598566f/shipping/1080' if continuous else BASE/'after/1080'
    baseline = game.read(baseline_dir/'captures.json')
    target = OUT/'shipping/1080'
    overlay = packet(BASE/'after-overlay',OUT/'bundle',OUT/'mounted')
    seed = EV/'Surface577/terminal-r10/shipping/720/crew-seed.json'
    def validate(metrics):
        assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
        for old,new in zip(baseline['samples'],metrics['samples'],strict=True):
            assert all(new[k]==old[k] for k in ('file','camera','rotation','exposure','fov','external'))
            assert all(new['meshParts'][k]==v for k,v in old['meshParts'].items() if k not in MODELS)
            for name in MODELS:
                shape = new['meshParts'][name]
                assert shape['mesh']==f'{FOLDER}/Meshes/{name}.{name}' and shape['collision']==0
                assert shape['triangles']==sum(game.read(OUT/'reopen.json')[name]['triangles'])
    if not (target/'captures.json').exists():
        exterior.observe_stop_request()
        game.capture('Distribution725',binary=exe,folder=target,bundle_dir=overlay,seed=seed,
                     height=1080,base_version=821,fixed_step=True,expected_images=names,distribution_check=validate)
    validate(game.read(target/'phase-110.json')['presentationMetrics'])
    data=game.read(target/'client-safety.json')
    assert data['exitCode']==data['windows']==data['endpoints']==0
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np
    cameras=game.read(EV/'K01ShoulderTailOptions/camera/camera-info.json')
    frames={}
    for view,name in zip(('whole','close'),names):
        old=baseline_dir/name
        new=target/name
        assert game.digest(old)==baseline['images'][name]
        assert game.digest(new)==game.read(target/'captures.json')['images'][name]
        box=(870,395,1615,991) if GRAPHITE and view=='close' else cameras[view]['crop']
        with Image.open(old) as im: before=im.convert('RGB').crop(box)
        with Image.open(new) as im: after=im.convert('RGB').crop(box)
        width,height=before.size
        sheet=Image.new('RGB',(2*width+6,height+48),'#20282c')
        font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
        pen=ImageDraw.Draw(sheet)
        labels=('D2   原肩壳','D2   连续肩壳') if continuous else ('MAIN828   原机位实拍','D2   隔离客户端实拍')
        if GEOMETRY.name == 'graphite-hem-wide':
            labels = ('上一版  ·  2.9 cm 黑边', '加宽版  ·  4.5 cm 黑边')
        elif GRAPHITE:
            labels = ('去缝肩壳', '去缝肩壳 · 石墨黑折边')
        for i,(label,img) in enumerate(zip(labels,(before,after))):
            pen.text((i*(width+6)+14,7),label,font=font,fill='#f0efeb')
            sheet.paste(img,(i*(width+6),48))
        sheet.save(OUT/(view+'-pair.jpg'),quality=96,subsampling=0)
        diff=np.abs(np.asarray(after,dtype=np.int16)-np.asarray(before,dtype=np.int16)).max(axis=-1)
        frames[view]=dict(before=str(old),after=str(new),crop=box,changedAbove12=int((diff>12).sum()),
                          beforeSHA=game.digest(old),afterSHA=game.digest(new))
    game.write(OUT/'review.json',dict(frames=frames,installed=False,isolatedShipping=True))
    prior=ROOT/'8a43985d8dd8/shipping/1080/stern-whole.png'
    if GEOMETRY.name=='r2' and prior.is_file():
        # The unclosed inner edge was on the far shoulder beside the centre panel.
        originals=[BASE/'after/1080/stern-whole.png',prior,target/'stern-whole.png']
        crop=(423,467,578,608)
        sheet=Image.new('RGB',(3*310+8,324),'#20282c')
        pen=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
        for i,(label,src) in enumerate(zip(('MAIN828','D2  第一版','D2  内侧收口'),originals)):
            with Image.open(src) as img:
                sheet.paste(img.crop(crop).resize((310,282),Image.Resampling.NEAREST),(314*i,42))
            pen.text((314*i+8,7),label,font=font,fill='#f0efeb')
        sheet.save(OUT/'inner-return.jpg',quality=98,subsampling=0)
        # Select the observed dark wedge in R1, using the same pixels for R2.
        roi=(481,505,533,553)
        arrays=[]
        for src in originals:
            with Image.open(src) as img:arrays.append(np.array(img.convert('L').crop(roi),dtype=np.int16))
        a,b,c=arrays;first=a-b>55
        game.write(OUT/'inner-return.json',dict(frame='stern-whole 1080',roi=roi,firstDarkPixels=int(first.sum()),
                   stillDarkAtOriginalPixels=int(np.sum((a-c>55)&first)),deltaAtR1DarkMedian=float(np.median((c-b)[first])),
                   rawMedianBaseline=float(np.median(a[first])),rawMedianR1=float(np.median(b[first])),rawMedianR2=float(np.median(c[first]))))


@contextmanager
def fresh_import_folder(game, content):
    # The legacy FBX reimport path drops donor faces. A new private folder uses
    # the same first-import pipeline as the accepted closed shoulder.
    assert content.resolve() == (LAB/'Automation/Work/Release382Assets/Content/K01ShoulderD2').resolve()
    saved = OUT/'previous-private-assets'
    native = OUT/'imported-private-assets'
    assert not saved.exists() and not native.exists()
    hashes = lambda root: {p.relative_to(root).as_posix(): game.digest(p) for p in root.rglob('*') if p.is_file()}
    present = content.exists()
    before = hashes(content) if present else {}
    if present:
        content.rename(saved)
    try:
        yield
    finally:
        if content.exists():
            content.rename(native)
        if present:
            saved.rename(content)
        assert hashes(content) == before
        game.write(OUT/'host-restored.json',dict(existed=present,files=before))


def run(action):
    global OUT
    sys.path[:0]=[str(LAB/'Tools/Exterior748'),str(LAB/'Tools/K01Bedding')]
    from outlet827_stage import game, exterior, use_host_shell, background_scope
    from living_photo821 import observer_client
    from service_wall_b3_client import packet
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    use_host_shell()
    if action!='observer':
        fbxdir=GEOMETRY/'fbx'
        textures = GEOMETRY/'textures'
        if not textures.is_dir():
            textures = (GEOMETRY.parent/'continuous'/'textures' if GEOMETRY.name=='continuous-flush'
                        else HERE.parent/'textures')
        inputs=[fbxdir/(part+'.fbx') for part in MODELS]+[
            textures/f'T_K01_D2_{s}_{k}.png' for s in STYLES for k in ('BC','N','ORM')]
        signature={f.name:game.digest(f) for f in inputs}|{'import':game.digest(HERE/'native.py')}
        import hashlib
        key=hashlib.sha256(json.dumps(signature,sort_keys=True).encode()).hexdigest()[:12]
        OUT=ROOT/key
    OUT.mkdir(exist_ok=True,parents=True)
    with background_scope(OUT,task='private D2 shoulder visual review'):
        if action=='observer':
            print(observer_client(ROOT/'observer',source()));return
        if action=='photo':
            capture(game,exterior,packet,observer_client(ROOT/'observer',source()));return
        dependencies=exterior.dependencies(dict(material=PARENT,old=ORIGINAL))
        content=game.host/'Content/K01ShoulderD2'
        assert content.resolve().parent==(LAB/'Automation/Work/Release382Assets/Content').resolve()
        revision=game.read(OUT/'inputs.json') if (OUT/'inputs.json').is_file() else None
        assert not revision or revision==signature, 'asset inputs changed, use a new candidate output'
        game.write(OUT/'inputs.json',signature)
        exterior.OUT=OUT
        exterior.observe_stop_request();game.guard.idle(game.host)
        if GRAPHITE and (OUT/'bundle/files.json').is_file():
            assert (OUT/'host-restored.json').is_file()
            return
        private=fresh_import_folder(game,content) if GRAPHITE else nullcontext()
        with exterior.stage(dependencies), private:
            for phase in ['import','reopen']:
                if (OUT/f'{phase}.json').is_file():continue
                command=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(HERE/'native.py'),*game.guard.FLAGS]
                env=dict(os.environ,WAYFARER_COMMANDLET='1',WF_K01_D2=phase,WF_D2_LAB=str(LAB),WF_D2_RUN_OUT=str(OUT),WF_D2_GEOMETRY=str(GEOMETRY),PYTHONDONTWRITEBYTECODE='1')
                env['WF_D2_TEXTURES']=str(textures)
                previous=ROOT/'8a43985d8dd8'
                if GEOMETRY.name=='r2' and (previous/'reopen.json').is_file():
                    old=game.read(previous/'inputs.json')
                    assert all(old[n]==v for n,v in signature.items() if n.endswith('.png'))
                    env['WF_D2_KEEP_MATERIALS']='1'
                with exterior.reserve('texture'):
                    game.run_tool(command,game.host,phase,OUT,env)
                assert (OUT/f'{phase}.json').is_file()
            assert game.read(OUT/'import.json')==game.read(OUT/'reopen.json')
            paths=mounts()
            game.write(OUT/'asset.json',dict(asset=paths[0],cookSinglePackageNoRefs=True))
            if not (OUT/'bundle/files.json').is_file():
                game.bundle(OUT,Path(paths[0][6:]),'K01ShoulderD2Cook_'+key,assets_only=True,extra_assets=paths[1:],container_name='zzzzK01ShoulderD2_P')
        print(OUT/'bundle/files.json',flush=True)


if __name__=='__main__':
    run(sys.argv[1])
