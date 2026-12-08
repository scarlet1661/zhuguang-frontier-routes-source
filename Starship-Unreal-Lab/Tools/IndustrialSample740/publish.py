"""Stage the ordinary industrial rack client, then publish only its visually accepted build."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

from prepare import (BASE, E, HERE, LAB, MESH, NORMAL, OUT, P0, PAK, TABLE,
                     FBX, MANIFEST, game, observe_stop_request, read, release, sha, write)
from beacon_distance671 import build
from Workflow import acceptance, plan
from Workflow.resource_budget import reserve

PROGRAM = LAB/'Builds/Wayfarer-Playable-740/Windows'
POSES = ('industrial-hall-entry','industrial-hall-counter')
SEED = E/'Review500/industrial-seed.json'
RACK = OUT/'native'/MESH.name
LAYOUT = OUT/'bundle/assembly.json'
PRIVATE = LAB/plan.SOURCE/'WayfarerRuntime/Private'


def native():
    receipt = read(OUT/'native-ready.json')
    assert (receipt['fbx'],receipt['manifest'],receipt['frozenHostRestored']) == (FBX,MANIFEST,True)
    assert sha(OUT/'bundle/files.json') == receipt['bundle'] == plan.RACK_BUNDLE_740
    assert read(OUT/'native/create.json') == read(OUT/'native/reopen.json')
    assert sha(RACK) == receipt['native'] and sha(LAYOUT) == receipt['layout'] == sha(P0/'bundle/assembly.json')
    files = read(OUT/'bundle/files.json')
    assert set(files) == {PAK+suffix for suffix in ('.pak','.utoc','.ucas')}
    assert all(sha(OUT/'bundle'/name)==value for name,value in files.items())
    return files


def prepare():
    native()
    NORMAL.mkdir(parents=True,exist_ok=True)
    assert read(BASE/'static.json')['version']==739
    inputs = [PRIVATE/'WayfarerStationInterior.cpp',PRIVATE/'WayfarerHall501Audit.inl',RACK,LAYOUT,
              HERE/'prepare.py',HERE/'import_rack.py',Path(__file__),Path(game.__file__),
              Path(plan.__file__),Path(release.playable.__file__)]
    pins = read(BASE/'acceptance-plan.json')['options']['baseline_sources']
    scope = plan.create(inputs,task='MAIN740',publish=True,baseline=BASE/'static.json',baseline_sources=pins,
        scope_review='One optional decoration at the industrial counter, no collision or change to the trade point. Compare the hall and counter with P0 in both resolutions, open a sale quote from the counter and cancel. Preserve unrelated sources at MAIN739.')
    assert not scope['fullRegression']
    assert {Path(n).name for n in scope['sourceDelta']}=={'WayfarerStationInterior.cpp','WayfarerHall501Audit.inl'}
    write(NORMAL/'acceptance-plan.json',scope)
    write(NORMAL/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in POSES])
    acceptance.freeze(NORMAL,740)


def stage():
    lock = acceptance.freeze(NORMAL,740)
    scope = read(NORMAL/'acceptance-plan.json')
    target = OUT/'shipping-build'
    if not (target/'build.json').exists():
        pins = {k:LAB/v for k,v in scope['options']['baseline_sources'].items()}
        with reserve('build'):
            build(target,740,isolated_sources=pins)
    compiled = read(target/'build.json')
    assert compiled['sourceHashes']==scope['sourceHashes'] and compiled['ordinarySources'] and compiled['hostRestored']
    old = read(BASE/'static.json')
    sources = {n:(Path(old['root'])/n,v) for n,v in old['hashes'].items()}
    guide = '开始游玩.txt'
    before = sources[guide][0].read_bytes()
    assert before.count(b'MAIN739')==1
    if not (NORMAL/guide).exists():
        (NORMAL/guide).write_bytes(before.replace(b'MAIN739',b'MAIN740'))
    assert (NORMAL/guide).read_bytes()==before.replace(b'MAIN739',b'MAIN740')
    sources[guide] = (NORMAL/guide,sha(NORMAL/guide))
    sources[game.exe.as_posix()] = (target/compiled['binary'],compiled['sha256'])
    for n,v in native().items():
        key='WayfarerCandidate/Content/Paks/'+n
        assert key not in sources
        sources[key]=(OUT/'bundle'/n,v)
    for n,(src,expected) in sources.items():
        dst=PROGRAM/n
        assert dst.resolve().is_relative_to(PROGRAM.resolve()) and not {'playerdata','saved','userdir'}.intersection(x.lower() for x in Path(n).parts)
        if not dst.exists():
            dst.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,dst)
        assert sha(dst)==expected,n
    assert {p.relative_to(PROGRAM).as_posix() for p in PROGRAM.rglob('*') if p.is_file()}==sources.keys()
    write(NORMAL/'static.json',dict(old,version=740,root=str(PROGRAM),exe=str(PROGRAM/game.exe),launcher=str(PROGRAM/'逐光.exe'),
          hashes={n:v for n,(_,v) in sources.items()},sourceHashes=compiled['sourceHashes']))
    write(NORMAL/'plan.json',dict(version=740,testOnly=False,hostRestored=True,normalExecutableSHA=compiled['sha256'],
          acceptancePlanSHA256=lock['planSHA256']))


def photograph(h):
    folder=NORMAL/'shipping'/str(h)
    if not (folder/'captures.json').exists():
        game.capture('Hall501',base_version=740,base_content_only=True,folder=folder,height=h,seed=SEED,fixed_step=True)


def install():
    acceptance.verify(NORMAL,740)
    old=read(BASE.parent/'desktop-installation.json')
    assert old['version']==739 and all(sha(Path(link['path']))==link['sha256'] for link in old['links'])
    native()
    stock=read(P0/'admission.json')['installedLayoutSHA']
    assert sha(LAB/TABLE) in (stock,sha(LAYOUT))
    assert not (LAB/MESH).exists() or sha(LAB/MESH)==sha(RACK)
    backup=OUT/'rollback-editor'/TABLE
    if not backup.exists():
        assert sha(LAB/TABLE)==stock
        backup.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(LAB/TABLE,backup)
    assert sha(backup)==stock
    game.guard.idle(LAB)
    if not (NORMAL/'installed.json').exists():
        subprocess.run([sys.executable,'-B',str(LAB/'Tools/Workflow/planned_release.py'),'install','--version','740',
                        '--evidence',str(NORMAL),'--previous-receipt',str(BASE/'installed.json')],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    install_receipt=read(NORMAL/'installed.json')
    assert install_receipt['installed'] and not install_receipt['personalSaveAccessed'] and install_receipt['version']==740
    for dst,src,prior in ((LAB/MESH,RACK,None),(LAB/TABLE,LAYOUT,stock)):
        current=sha(dst) if dst.exists() else None
        if current==sha(src):
            continue
        assert current==prior
        dst.parent.mkdir(parents=True,exist_ok=True)
        tmp=dst.with_suffix('.stage740')
        assert not tmp.exists()
        shutil.copy2(src,tmp)
        assert sha(tmp)==sha(src) and (sha(dst) if dst.exists() else None)==prior
        os.replace(tmp,dst)
    assert all(sha(Path(install_receipt['target'])/n)==v for n,v in read(NORMAL/'static.json')['hashes'].items())
    assert all(sha(Path(install_receipt['rollback'])/n)==v for n,v in read(BASE/'static.json')['hashes'].items())
    assert all(sha(Path(link['path']))==link['sha256'] for link in old['links'])
    exe=Path(old['executable'])
    assert exe==Path(install_receipt['target'])/game.exe and sha(exe)==read(NORMAL/'plan.json')['normalExecutableSHA']
    write(OUT/'desktop-installation.json',dict(old,task='MAIN740',version=740,executableSha256=sha(exe),
          priorReceipt=str(BASE/'installed.json'),programReceipt=str(NORMAL/'installed.json'),
          rollback=install_receipt['rollback'],editorAssemblyRollback=str(backup),meshCount=1,bundles=1))
    subprocess.run([sys.executable,'-B',str(LAB/'Tools/Workflow/versions.py')],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    entries=read(E/'Workflow290/versions.json')['entries']
    assert all(any(e['role']==role and e['version']=='MAIN740' for e in entries) for role in ('桌面快捷方式','本机可玩版'))


if __name__=='__main__':
    for action in sys.argv[1:]:
        observe_stop_request()
        if action in ('720','1080'):
            photograph(int(action))
        else:
            {'prepare':prepare,'build':stage,'install':install}[action]()
