"""Build a fresh normal playable preview, then replace only the old program whitelist.

Never enumerates, reads, backs up or replaces PlayerData or any personal profile.
The isolated flight test executable is never published.
"""
import ctypes, importlib.util, os, shutil, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode=True
import shipping as candidate
LAB=candidate.LAB; E=candidate.E; HOST=candidate.HOST; SOURCE=candidate.SOURCE
read=candidate.read; write=candidate.write; sha=candidate.sha; guard=candidate.guard
OUT=E/'Flight275-20261031/playable'
DEST=LAB/'Builds/Wayfarer-Playable-275'
LIVE=LAB/'Builds/Wayfarer-Playable-273/Windows'
OLD=E/'Playable273-20261031/static.json'
spec=importlib.util.spec_from_file_location('preview273',candidate.TOOLS/'Playable273/package.py')
preview=importlib.util.module_from_spec(spec);spec.loader.exec_module(preview)

def idle():
    # Read-only process inventory; do not close user programs.
    q="[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); Get-CimInstance Win32_Process | Select-Object Name,ExecutablePath,CommandLine | ConvertTo-Json -Compress"
    r=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',q],capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    # JSON escapes Windows path separators. Compare the decoded strings so a
    # running instance under the Chinese workspace path is detected as well.
    import json
    rows=json.loads(r.stdout.decode('utf-8-sig'))
    for proc in rows if isinstance(rows,list) else [rows]:
        fields=[(proc.get(k) or '').lower() for k in ('ExecutablePath','CommandLine')]
        assert not any(str(p).lower() in v for p in (HOST,DEST,LIVE) for v in fields),'Build or playable entry is in use'

def paths():
    p=read(OUT/'plan.json');assert p==read(HOST/'playable275-marker.json')
    assert p['candidate']==str(DEST) and not p['testOnly']
    assert candidate.hashes(LAB)==p['sourceHashes'] and candidate.hashes(HOST)==p['hostSourceHashes']
    assert all(sha(LAB/n)==h for n,h in p['productionHashes'].items())
    assert all(sha(HOST/'Config'/n)==h for n,h in p['configHashes'].items())
    return HOST,DEST

def prepare():
    assert not (OUT/'plan.json').exists() and not DEST.exists()
    candidate.paths();idle()
    review=read(candidate.OUT/'visual-review.json');assert review['passedForContinuousFlightPreview']
    for size in (1080,720):
        r=read(candidate.OUT/f'shipping-{size}.json');assert r['passed'] and r['pid'] is None
    assert shutil.disk_usage(HOST).free>12*1024**3
    OUT.mkdir(parents=True);backup=OUT/'host-before'
    shutil.copytree(HOST/SOURCE,backup/'Source');shutil.copytree(HOST/'Config',backup/'Config')
    shutil.copytree(LAB/SOURCE,HOST/SOURCE,dirs_exist_ok=True)
    private=HOST/SOURCE/'WayfarerRuntime/Private'
    fixture=private/'FlightRuntime.inl'
    if fixture.exists():
        assert sha(fixture)==candidate.read(candidate.OUT/'plan.json')['fixtureHash'];fixture.unlink()
    assert 'FlightRuntime275' not in (private/'WayfarerPackageAudit.cpp').read_text('utf-8-sig')
    save=private/'WayfarerSaveStore.cpp'
    t=save.read_text('utf-8-sig');before='FPaths::ProjectSavedDir()/TEXT("WayfarerRuntime/campaign-unreal.json")'
    assert t.count(before)==1
    save.write_text(t.replace(before,'FPaths::ProjectDir()/TEXT("PlayerData/campaign-unreal.json")'),'utf-8')
    config=(HOST/'Config/DefaultGame.ini').read_text('utf-8-sig')
    assert config.count('ContinuousRoutes=True')==1 and config.count('ChaseCamera=True')==1
    p=dict(task='MAIN275',purpose='standalone-playable-preview',host=str(HOST),candidate=str(DEST),testOnly=False,
        desktopEligible=False,sourceHashes=candidate.hashes(LAB),hostSourceHashes=candidate.hashes(HOST),
        productionHashes=read(candidate.OUT/'plan.json')['production'],
        configHashes={p.name:sha(p) for p in (HOST/'Config').glob('*.ini')},personalSaveAccessed=False)
    write(OUT/'plan.json',p);write(HOST/'playable275-marker.json',p)
    print('Prepared fresh normal preview; no isolated flight fixture',flush=True)

def build():
    paths();preview.OUT=OUT;preview.DEST=DEST;preview.paths=paths;preview.build()
    root=DEST/'Windows'
    (root/'开始游玩.txt').write_text('逐光 · 可玩预览版 275\n\n双击“逐光.exe”。请保留完整文件夹，不要只发送 EXE。\n\n本轮接入连续航路和追尾相机；V 切换座舱/外部视角，C 导航接管，X 制动。\n选择异港新航程可体验离港、量子和进近；已有途中存档保持原航路规则，到站后新航程生效。\n\n星系远景、前方运动参照和全部视觉表现仍在完善，本版不代表完整美术验收。\n存档位置仍为 WayfarerCandidate/PlayerData；更新程序不会读取或覆盖它。\n退出请使用菜单“保存并退出”。\n','utf-8-sig')
    static=read(OUT/'static.json')
    static['hashes']={p.relative_to(root).as_posix():sha(p) for p in root.rglob('*') if p.is_file()}
    static['version']=275;write(OUT/'static.json',static)
    print('Normal preview 275 ready for final packaged-client checks',flush=True)

def install(prior_version=273, version=275):
    paths();idle()
    if version>=394:
        sys.path.insert(0,str(LAB/'Tools'))
        from Workflow.acceptance import verify
        write(OUT/'acceptance-verified.json',verify(OUT,version))
    else:
        r=read(OUT/'flight1080.json');assert r['passed'] and r['pid'] is None
        assert read(OUT/'visual-review.json')['passed']
    old=read(OLD);new=read(OUT/'static.json');root=Path(new['root'])
    public={}
    if version>=1001:
        from Workflow import public_release as edition
        public=edition.identity(LAB)
        header=edition.HEADER.relative_to('Plugins/WayfarerRuntime/Source').as_posix()
        assert new['sourceHashes'][header]==sha(LAB/edition.HEADER)
        guide=root/'开始游玩.txt'
        assert sha(guide)==new['hashes'][guide.name]
        assert guide.read_text('utf-8-sig').splitlines()[:2]==[edition.heading(public),public['updateName']]
    assert Path(old.get('target') or old['root'])==LIVE and root==DEST/'Windows' and new['purpose']=='standalone-playable-preview'
    assert new['version']==version and old.get('version',prior_version)==prior_version
    before,after=set(old['hashes']),set(new['hashes'])
    patch={'WayfarerCandidate/Content/Paks/Berth711_P'+s for s in ('.pak','.utoc','.ucas')}
    added,retired=after-before,before-after
    if added or retired:
        approved = {}
        if (prior_version,version)==(738,739):
            from Workflow.plan import PUMP_BUNDLE_739
            manifest=E/'PumpTray739/combined/files.json'
            assert sha(manifest)==PUMP_BUNDLE_739
            approved={'WayfarerCandidate/Content/Paks/'+n:v for n,v in read(manifest).items()}
        elif (prior_version,version)==(739,740):
            from Workflow.plan import RACK_BUNDLE_740
            manifest=E/'IndustrialSample740/bundle/files.json'
            assert sha(manifest)==RACK_BUNDLE_740
            approved={'WayfarerCandidate/Content/Paks/'+n:v for n,v in read(manifest).items()}
        elif (prior_version,version)==(740,741):
            from Workflow.plan import PUMP_BUNDLE_741
            manifest=E/'PumpShoulder741/neck-r2/bundle/files.json'
            assert sha(manifest)==PUMP_BUNDLE_741
            approved={'WayfarerCandidate/Content/Paks/'+n:v for n,v in read(manifest).items()}
        elif (prior_version,version)==(741,742):
            from Workflow.plan import flange_bundle_742
            approved=flange_bundle_742(LAB)
        elif (prior_version,version)==(747,748):
            from Workflow.plan import exterior_bundle_748
            approved=exterior_bundle_748(LAB)
        elif (prior_version,version)==(748,752):
            from Workflow.plan import cowl_bundle_752
            approved=cowl_bundle_752(LAB)
        elif (prior_version,version)==(754,755):
            from Workflow.plan import curtain_bundle_755
            approved=curtain_bundle_755(LAB)
        elif (prior_version,version)==(758,760):
            from Workflow.plan import cabin_lockers_bundle_760
            approved=cabin_lockers_bundle_760(LAB)
        elif (prior_version,version)==(760,782):
            from Workflow.plan import bunk_art_782
            approved={n:h for n,(_,h) in bunk_art_782(LAB)[1].items()}
        elif (prior_version,version)==(782,786):
            from Workflow.plan import bedding_art_786
            approved={n:h for n,(_,h) in bedding_art_786(LAB)[1].items()}
        elif (prior_version,version)==(786,808):
            from Workflow.berth808 import release_files
            approved = {name: sha for name, (_,sha) in release_files(LAB).items()}
        elif (prior_version,version)==(808,809):
            from Workflow.galley809 import release_files
            approved = {name: sha for name, (_,sha) in release_files(LAB).items()}
        elif (prior_version,version)==(809,820):
            from Workflow.galley_dining820 import release_files
            approved = {name: sha for name, (_,sha) in release_files(LAB).items()}
        elif (prior_version,version)==(820,821):
            from Workflow.k01_backlog821 import release_files
            approved = {name: sha for name, (_,sha) in release_files(LAB).items()}
        elif (prior_version,version)==(821,822):
            from Workflow.duty_tablet822 import release_files
            approved = {name: sha for name, (_,sha) in release_files(LAB).items()}
        elif (prior_version,version)==(822,826):
            from Workflow.breakfast826 import release_files
            approved = {name: sha for name, (_,sha) in release_files(LAB).items()}
        elif (prior_version,version)==(826,1000):
            from Workflow.exterior1000 import release_files
            approved = {name: sha for name, (_,sha) in release_files(LAB).items()}
        elif (prior_version,version)==(1001,1002):
            photo='Content/Slate/Wayfarer298/title-kestrel.png'
            approved={'WayfarerCandidate/'+photo:sha(LAB/photo)}
        elif (prior_version,version)==(1002,1008):
            from Workflow.helm1008 import release_files
            approved={name:h for name,(_,h) in release_files(LAB).items()}
        elif (prior_version,version)==(1008,1009):
            from Workflow.integrated1009 import additions
            approved=additions(LAB)
        elif (prior_version,version)==(755,758):
            from Workflow.plan import pilot_seat_bundle_758
            approved=pilot_seat_bundle_758(LAB)
        elif (prior_version,version)==(742,744):
            manifest=E/'LockerDrawer744/bundle/files.json'
            assert sha(manifest)=='98b504c4fa4ca8ce026b95a305c001a219d279069d9de235e348f184037411aa'
            approved={'WayfarerCandidate/Content/Paks/'+n:v for n,v in read(manifest).items()}
        elif (prior_version,version)==(744,745):
            manifest=E/'LockerWorktop745/bundle/files.json'
            assert sha(manifest)=='20d46bad8451a9514f797aec31951fc153f4c9bf330221bcc1810bdca0f5ad7d'
            approved={'WayfarerCandidate/Content/Paks/'+n:v for n,v in read(manifest).items()}
        notch={'WayfarerCandidate/Content/Paks/C00Notch713_P'+s for s in ('.pak','.utoc','.ucas')}
        cluster={'WayfarerCandidate/Content/Paks/RockCluster714_2_P'+s for s in ('.pak','.utoc','.ucas')}
        fold={'WayfarerCandidate/Content/Paks/OreBin715_3_P'+s for s in ('.pak','.utoc','.ucas')}
        assert ((prior_version,version)==(701,711) and added==patch and not retired) or (
            prior_version==711 and version>711 and retired==patch and not added) or (
            (prior_version,version)==(712,713) and added==notch and not retired) or (
            (prior_version,version)==(713,714) and added==cluster and not retired) or (
            (prior_version,version)==(714,715) and added==fold and not retired) or (
            (prior_version,version)==(715,716) and not retired and
              added=={'WayfarerCandidate/Content/Paks/IndustrialCounter716_4_P'+s for s in ('.pak','.utoc','.ucas')}) or (
              (prior_version,version)==(716,717) and not retired and
              added=={'WayfarerCandidate/Content/Paks/IndustrialDoorFrame717_5_P'+s for s in ('.pak','.utoc','.ucas')}) or (
              (prior_version,version)==(718,719) and not retired and
              added=={'WayfarerCandidate/Content/Paks/DeskShelter719_6_P'+s for s in ('.pak','.utoc','.ucas')}) or (
              (prior_version,version)==(720,721) and not retired and
              added=={'WayfarerCandidate/Content/Paks/CoolingService_9_P'+s for s in ('.pak','.utoc','.ucas')}) or (
              (prior_version,version)==(723,724) and not retired and
              added=={'WayfarerCandidate/Content/Paks/WholeMotherRock_7_P'+s for s in ('.pak','.utoc','.ucas')}) or (
              (prior_version,version)==(724,725) and not retired and
              added=={'WayfarerCandidate/Content/Paks/Distribution725_7_P'+s for s in ('.pak','.utoc','.ucas')}) or (
              (prior_version,version)==(725,726) and not retired and
              added=={'WayfarerCandidate/Content/Paks/zzCabinetType726_12_P'+s for s in ('.pak','.utoc','.ucas')}) or (
              (prior_version,version)==(726,727) and not retired and
              added=={'WayfarerCandidate/Content/Paks/zzCircuit16_13_P'+s for s in ('.pak','.utoc','.ucas')}) or (
              (prior_version,version)==(727,728) and not retired and
              added=={'WayfarerCandidate/Content/Paks/zzServiceSillR3_15_P'+s for s in ('.pak','.utoc','.ucas')}) or (
              (prior_version,version)==(729,730) and not retired and
              added=={'WayfarerCandidate/Content/Paks/zzK01Frames730_16_P'+s for s in ('.pak','.utoc','.ucas')}) or (
              (prior_version,version)==(730,731) and not retired and
              added=={'WayfarerCandidate/Content/Paks/zzServiceHeader731_17_P'+s for s in ('.pak','.utoc','.ucas')}) or (
              (prior_version,version)==(731,737) and not retired and
              added=={'WayfarerCandidate/Content/Paks/PumpCore737_24_P'+s for s in ('.pak','.utoc','.ucas')}) or (
              (prior_version,version)==(737,738) and not retired and
              added=={'WayfarerCandidate/Content/Paks/zzPumpCore738_25_P'+s for s in ('.pak','.utoc','.ucas')}) or (
              approved and not retired and added==approved.keys() and
              all(new['hashes'][n]==v for n,v in approved.items())), 'Unreviewed program file change'
    keys=sorted(before|after)
    for rel in keys:
        assert '..' not in Path(rel).parts and not Path(rel).is_absolute()
        assert not any(x.lower() in ('playerdata','saved','verification','userdir') for x in Path(rel).parts)
        for base in (root,LIVE):
            target=base/rel
            assert target.resolve().is_relative_to(base.resolve()) and not target.is_symlink()
        if rel in before:assert sha(LIVE/rel)==old['hashes'][rel]
        else:assert not (LIVE/rel).exists()
        if rel in after:assert sha(root/rel)==new['hashes'][rel]
        else:assert not (root/rel).exists()
    rollback=OUT/f'rollback-{prior_version}-program'
    reuse=rollback.exists()
    if reuse:
        assert not rollback.is_symlink() and rollback.resolve().parent==OUT.resolve()
        assert {p.relative_to(rollback).as_posix() for p in rollback.rglob('*') if p.is_file()}==before
    else:
        rollback.mkdir()
    # Immutable hard links avoid another full program copy. Replacement uses
    # os.replace (new inode), never writes into the linked old contents.
    for rel in sorted(before):
        dst=rollback/rel
        if not reuse:
            dst.parent.mkdir(parents=True,exist_ok=True);os.link(LIVE/rel,dst)
        assert dst.resolve().is_relative_to(rollback.resolve()) and not dst.is_symlink()
        assert sha(dst)==old['hashes'][rel]
    changed=[]
    try:
        for rel in keys:
            if rel in retired:
                (LIVE/rel).unlink();changed.append(rel);continue
            if new['hashes'][rel]==old['hashes'].get(rel):continue
            src=root/rel;dst=LIVE/rel;temp=dst.with_name(dst.name+f'.update{version}')
            if rel in added:dst.parent.mkdir(parents=True,exist_ok=True)
            assert not temp.exists();shutil.copy2(src,temp);assert sha(temp)==new['hashes'][rel]
            if rel in added:os.rename(temp,dst)
            else:os.replace(temp,dst)
            changed.append(rel)
        assert all(sha(LIVE/rel)==new['hashes'][rel] for rel in after)
        assert all(not (LIVE/rel).exists() for rel in retired)
    except BaseException:
        for rel in changed:
            if rel in added:
                (LIVE/rel).unlink();continue
            dst=LIVE/rel;temp=dst.with_name(dst.name+f'.rollback{version}')
            assert not temp.exists();os.link(rollback/rel,temp);os.replace(temp,dst)
        raise
    write(OUT/'installed.json',dict(task=f'MAIN{version}',installed=True,target=str(LIVE),launcher=str(LIVE/'逐光.exe'),
        files=len(after),replaced=len(changed),hashes=new['hashes'],rollback=str(rollback),personalSaveAccessed=False,
        unityChanged=False,desktopUpdated=False,editorUpdated=False,version=version,**public))
    print('Updated existing playable program only; personal profiles untouched',flush=True)
    import subprocess
    subprocess.run([sys.executable,'-B',str(LAB/'Tools/Workflow/versions.py')],check=True,creationflags=subprocess.CREATE_NO_WINDOW)

if __name__=='__main__':
    assert guard.normal_token(guard.kernel.GetCurrentProcess());ctypes.windll.kernel32.SetErrorMode(0x8003)
    assert len(sys.argv)==2 and sys.argv[1] in ('prepare','build','install')
    {'prepare':prepare,'build':build,'install':install}[sys.argv[1]]()
