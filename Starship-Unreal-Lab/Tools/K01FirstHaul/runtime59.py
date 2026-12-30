"""UE 5.9: fresh cook, replayable staging and read-only lab mounts for the same game.

The 5.8 client contributes only a measured package map, source art and fourteen
version-neutral loose files (fonts/credits/data and visual assets). No 5.8
binaries, shaders, cooked content or Saved tree may enter the new programme.
"""
from pathlib import PurePosixPath
from tempfile import TemporaryDirectory
from project59 import *
from isolate import ROOT, verify, copy_fixed
from return_light import relight, KEY
from shipmark import MARK, sheet

STAGE=HOST/'Saved/StagedBuilds/Windows'
DEPOT=LAB/'Builds/K01-FirstHaul59'
PAKS=APP+'/Content/Paks/'
BASE=OUT/'H86-private.json'
def location(v):
    require(re.fullmatch(r'crossing[0-9]{3,4}',v) and iteration(v)>=170,'unregistered 5.9 candidate')
    return DEPOT/v/'Windows'
def safe(k):
    key=PurePosixPath(k)
    require(bool(k) and not key.is_absolute() and key.as_posix()==k and '\\' not in k and ':'not in k,k)
    require(not {p.lower() for p in key.parts}&{'..','saved','playerdata','config_backup','logs','crashes','intermediate','deriveddatacache'},k)
    require(all(p==p.strip(' .') for p in key.parts),k)
def inventory(root):
    require(root.is_dir() and root.resolve()==root,root)
    listing={}
    keys=set()
    for p in root.rglob('*'):
        k=p.relative_to(root).as_posix()
        require(not p.is_symlink() and not p.is_junction() and p.resolve()==p,k)
        if p.is_dir():continue
        safe(k)
        require(k.lower()not in keys and p.is_file(),k)
        keys.add(k.lower())
        listing[k]=digest(p)
    return listing

def resources(look):
    require(look=='vent','unreviewed lighting variant')
    data=load(BASE)
    require(data['root']==str(ROOT),'reference installation')
    extras={}
    for k,h in data['hashes'].items():
        if k=='NOTICES.txt' or (k.startswith(APP+'/Content/') and '/Paks/' not in k and '/PipelineCaches/' not in k):
            safe(k)
            require(Path(k).suffix.lower()in ('.txt','.png','.json')and (ROOT/k).resolve()==ROOT/k,k)
            require(digest(ROOT/k)==h,'changed loose file '+k)
            extras[k]=(ROOT/k).read_bytes()
    require(KEY in extras and len(extras)==14,'missing runtime data')
    extras[KEY]=relight(ROOT,look)
    mark,sha=sheet()
    require(MARK not in extras and digest(mark)==sha,'flight stamp changed')
    extras[MARK]=mark.read_bytes()
    return extras

def inspect_ufs(tools):
    # UnrealPak may write other JSON files matching these wildcards. Only
    # compare the original relative paths, never pick by base name.
    from heritage59 import data_files
    target=STAGE/APP/'Content/Paks'
    wanted=data_files()
    read={}
    settings=[]
    with TemporaryDirectory(prefix='check-ufs-',dir=HOST)as name:
        for n,pak in enumerate(sorted(target.glob('*.pak'))):
            dest=Path(name)/str(n)
            dest.mkdir()
            for i,filt in enumerate(('*.json','*Barlow-OFL.txt','*BarlowSemiCondensed-SemiBold.ttf','*title-hangar.png','*DefaultGame.ini')):
                run(f'check-ufs-{n}-{i}',[tools['pak'],pak,'-Extract',dest,'-Filter='+filt,
                      '-unattended','-nosplash','-notraceserver','-UTF8Output'])
            cfg=dest/APP/'Config/DefaultGame.ini'
            if cfg.is_file():settings.append(check_settings(cfg.read_text('utf-8-sig')))
            for item in wanted:
                for directory in (dest/APP/'Content',dest/'Content',dest):
                    f=directory/item
                    if f.is_file():
                        require(item not in read,'multiple data layers: '+item)
                        read[item]=digest(f)
    require(read==wanted,('cooked data changed',[k for k in wanted if wanted[k]!=read.get(k)]))
    require(settings==[GAME_SETTINGS],'no unique project game configuration in staged pak')
    return read,settings[0]

def transferable(path):
    # Stage from UAT, never from the development tree or a previous trial.
    safe(path)
    return (path.startswith(('Engine/',APP+'/Binaries/',APP+'/Content/',APP+'/Plugins/'))
            and Path(path).suffix.lower()not in ('.pdb','.map','.ubulk','.uasset','.uexp','.umap','.debug','.obj','.lib','.log','.bak','.key','.pem'))
def prime(v):
    import author59 as author
    files,spec=discover()
    target,probe=prepare(v,False)
    rec=proven(v,False)
    require(not rec['observer'] and rec['engine']==spec and all(rec[k]==h for k,h in probe.items()),'rebuild shipping with current inputs first')
    exe=HOST/'Binaries/Win64'/Path(EXE).name
    require(rec['exe']==digest(exe)==digest(target/exe.name),'HOST is not the certified player build')
    # 171 is the first 5.9 code and UFS correction. Its editable art is
    # exactly 170. Validate the original recipes and all 8,100 asset hashes.
    art={'crossing171':'crossing170','crossing172':'crossing170'}.get(v,v)
    if re.fullmatch('crossing[0-9]+',v) and int(v[8:])>=183:art='crossing182'
    jobs,source=author.authoring(art)
    native=load(REL/'native.json')
    require(native['engine']==spec and native['recipes']==author.sig(source),'native source set changed')
    wanted=author.mounted()
    require(author.hashes(wanted)==native['assets'],'stale native assets')
    # Collect all controlled materials/UFS, not the previous engine's .pak.
    data=author.data_files()
    require(author.hashes(data)==data,'missing raw content')
    return files,rec,dict(player=digest(target/'inputs.json'),native=digest(REL/'native.json'),
                         recipe=author.sig({j['task']:j['signature'] for j in jobs}))

def stage(v):
    import package_map59
    dst=location(v)
    rec=REL/(v+'-staged.json')
    with acceptance_session(), reserve('cook',timeout=600):
        tools,player,pinned=prime(v)
        extras=resources(player['returnLight'])
        pinned['loose']={k:hashlib.sha256(b).hexdigest()for k,b in extras.items()}
        require(dst.resolve()==dst and dst.is_relative_to(LAB/'Builds'),dst)
        if dst.exists():
            require(load(rec)['inputs']==pinned,'target occupied, build another iteration')
            certified(v,player)
            require(inventory(dst)==load(rec)['hashes'],'staged content changed')
            return
        require(not rec.exists() and STAGE.resolve()==STAGE,'stale stage certificate')
        stamp=REL/(v+'-cook.json')
        result=None
        if stamp.exists():
            previous=load(stamp)
            if (previous['inputs']==pinned and STAGE.is_dir()and previous['result']['exit']==0
                and previous['result']['output']==digest(REL/'cook-and-package.log')
                and inventory(STAGE)==previous['outputs']):
                result=previous['result']
        if not result:
            args=[tools['dotnet'],tools['uat'],'BuildCookRun','-nop4',f'-project={PROJECT}',
                    '-platform=Win64','-clientconfig=Shipping','-cook','-skipbuildeditor','-skipbuild',
                    '-stage','-pak','-iostore','-package','-NoZenStore','-unversionedcookedcontent',
                    '-unattended','-utf8output','-nosign','-additionalcookeroptions=-NoZenStore -unattended -NoSplash -NoCrashDialog -NoLiveCoding -notraceserver']
            result=run('cook-and-package',args,cwd=tools['uat'].parent,deadline=6600)
            store(stamp,dict(inputs=pinned,result=result,outputs=inventory(STAGE)))
        # Verify content while still outside the runtime depot.
        report=package_map59.verify(STAGE)
        require(report['files']==8100,'incomplete package set')
        ufs,settings=inspect_ufs(tools)
        listing={k:h for k,h in load(stamp)['outputs'].items() if transferable(k)}
        require(listing[EXE]==player['exe'],'stage binary changed')
        require(not set(listing).intersection(extras),'duplicate runtime resource')
        legacy=load(BASE)['hashes']
        for k,h in listing.items():
            if k.startswith(PAKS):require(h!=legacy.get(k),'old container: '+k)
        require(all(any(k.startswith(PAKS) and k.endswith(e) for k in listing) for e in ('.pak','.ucas','.utoc')),'no new containers')
        dst.parent.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(prefix='ready-',dir=dst.parent)as tmp:
            scratch=Path(tmp)/'Windows'
            for k,h in listing.items():copy_fixed(STAGE/k,scratch/k,h)
            for k,b in extras.items():
                p=scratch/k
                p.parent.mkdir(parents=True,exist_ok=True)
                with p.open('xb')as out:out.write(b)
                listing[k]=pinned['loose'][k]
            require(inventory(scratch)==listing,'stage digest mismatch')
            scratch.rename(dst)
        record=dict(inputs=pinned,root=str(dst),hashes=listing,assets=report,raw=ufs,gameSettings=settings,
                version=v,engine=player['engine'],light=player['returnLight'],source=player['gameSourceHash'],
                cook=result,bytes=sum((dst/k).stat().st_size for k in listing))
        store(rec,record)
        print('5.9 ready:',len(listing),record['bytes'],dst)

def certified(v,build):
    root=location(v)
    rec=load(REL/(v+'-staged.json'))
    require(str(root)==rec['root']and root.resolve()==root and rec['version']==build['version']==v,'isolated root displaced')
    require(rec['engine']==build['engine'] and build['targetEngine']==TRACK and
            rec['source']==build['gameSourceHash']and rec['light']==build['returnLight'],'runtime mismatched')
    require(rec['assets']['files']==8100 and len(rec['raw'])==11 and rec['cook']['exit']==0,'incomplete cook')
    from heritage59 import data_files
    require(rec['raw']==data_files(),'obsolete or mismatched data tables in cooked package')
    require(rec.get('gameSettings')==GAME_SETTINGS,'gameplay config not verified')
    player=OUT/(v+'-play')/'inputs.json'
    require(rec['inputs']['player']==digest(player)and load(player)['exe']==rec['hashes'][EXE],'player mismatch')
    return root,rec['hashes']

def materialize(root,listing,target,binary,h):
    require(target.absolute()==target.resolve() and not any(target.iterdir()),'not an empty independent target')
    require(digest(binary)==h,'unauthorized binary')
    expected={**listing,EXE:h}
    for k in expected:
        safe(k)
        src=root/k
        dst=target/k
        require(src.resolve()==src and dst.resolve()==dst and src.is_relative_to(root)and dst.is_relative_to(target),k)
        require(k=='NOTICES.txt' or transferable(k),k)
        dst.parent.mkdir(exist_ok=True,parents=True)
        if k==EXE:copy_fixed(binary,dst,h)
        elif k.startswith(PAKS)and k.endswith(('.pak','.ucas','.utoc')):os.link(src,dst)
        else:copy_fixed(src,dst,listing[k])
    require(inventory(target)==expected,'partial materialization')
    return expected

@contextlib.contextmanager
def instance(v,binary,look):
    ordinary()
    from edition import matches
    matches(v)
    observer=load(OUT/(v+'-fixture')/'inputs.json')
    root,listing=certified(v,observer)
    require(look==observer['returnLight'],'unrecorded lighting')
    with TemporaryDirectory(prefix='run-',dir=OUT)as folder:
        tmp=Path(folder)
        before=materialize(root,listing,tmp,binary,observer['exe'])
        try:yield tmp,before
        finally:verify(tmp,before)
if __name__=='__main__':stage(sys.argv[1])
