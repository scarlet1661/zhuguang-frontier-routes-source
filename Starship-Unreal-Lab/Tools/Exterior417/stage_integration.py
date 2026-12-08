"""Prepare a small reviewable patch now; apply only after the fixed GPU comparison passes."""
import argparse
import ast
import difflib
import hashlib
import json
import os
from pathlib import Path
import tempfile
import capture as c
import material_adapter as a

STAGE=a.OUT/'integration-staged'
RUNTIME='Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerExteriorPresentation411.h'
FILES=[RUNTIME,'Tools/UI298/release.py','Tools/Workflow/plan.py','Tools/Session370/capture.py']
def sha_bytes(b):return hashlib.sha256(b).hexdigest()
def replace_once(s,old,new):
    a.require(s.count(old)==1,'Patch anchor ambiguous: '+old[:90]);return s.replace(old,new)
def make_changes(name,s):
    if name==RUNTIME:
        s=replace_once(s,'{TEXT("part_02484"),4,6979}','{TEXT("part_02484"),5,6979}')
        s=replace_once(s,'    const bool Starboard=',
            '    if(FString(P.Id)==TEXT("part_02484"))return TEXT("/Game/Exterior417/Meshes/batch_013_part_02484.batch_013_part_02484");\n    const bool Starboard=')
        s=replace_once(s,'P.Slots-(Hull?1:0)','P.Slots-(Hull?2:0)')
        s=replace_once(s,'FName(TEXT("mat_k01port"));',
            'FName(I==3?TEXT("mat_k01port"):TEXT("mat_k01starboardhull"));')
        s=replace_once(s,'const TCHAR* Expected=FString(P.Id)==TEXT("part_02488")?',
            'const TCHAR* Expected=Hull&&I==4?\n                TEXT("/Game/Exterior417/Materials/MI_K01StarboardHullFore.MI_K01StarboardHullFore"):\n                FString(P.Id)==TEXT("part_02488")?')
        s=replace_once(s,'MAIN416 port and starboard sections applied','MAIN417 port and starboard hull materials applied')
    elif name=='Tools/UI298/release.py':
        anchor='    originals={f:f.read_bytes() if f.exists() else None for f in changes}'
        block="""    if version>=417:
        exterior=read(E/'Exterior417/asset-install.json')
        assert exterior['installed'] and len(exterior['files'])==4
        changes[config]+=b'\\n[/Script/UnrealEd.ProjectPackagingSettings]\\n+DirectoriesToAlwaysCook=(Path="/Game/Exterior417")\\n'
        for name,digest in exterior['files'].items():
            assert name.startswith('Content/Exterior417/') and sha(LAB/name)==digest
            changes[HOST/name]=(LAB/name).read_bytes()
"""
        s=replace_once(s,anchor,block+anchor)
    elif name=='Tools/Workflow/plan.py':
        s=replace_once(s,"'content/exterior412/meshes/batch_013_part_02479.uasset'}",
            "'content/exterior412/meshes/batch_013_part_02479.uasset',\n                'content/exterior417/meshes/batch_013_part_02484.uasset'}")
    elif name=='Tools/Session370/capture.py':
        anchor="            (LAB/'Automation/Evidence/Exterior416/normal').resolve(): (416, 'Exterior416'),"
        s=replace_once(s,anchor,anchor+"\n            (LAB/'Automation/Evidence/Exterior417/normal').resolve(): (417, 'Exterior417'),")
        s=replace_once(s,'normal_version in (411,416)','normal_version in (411,416,417)')
    if name.endswith('.py'):ast.parse(s,filename=name)
    return s
def prepare():
    a.require(not STAGE.exists(),'Existing prepared patch retained')
    changes={};diff=[]
    for name in FILES:
        raw=(a.LAB/name).read_bytes();old=raw.decode('utf-8-sig');new=make_changes(name,old)
        a.require(new!=old,'Empty integration change')
        data=new.encode('utf-8')
        changes[name]=(raw,data)
        diff.extend(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile=name,tofile=name))
    STAGE.mkdir(parents=True)
    rows=[]
    for name,(old,new) in changes.items():
        for lane,data in [('before',old),('after',new)]:
            p=STAGE/lane/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
        rows.append(dict(path=name,beforeSha256=sha_bytes(old),afterSha256=sha_bytes(new)))
    c.write(STAGE/'patch.json',dict(task='MAIN417',candidateManifestSha256=a.DIGEST,applied=False,files=rows,
        required='Same-package isolated Shipping720/1080 and explicit visual approval; then ordinary release check before desktop update.'))
    (STAGE/'changes.diff').write_text(''.join(diff),'utf-8')
    a.require(all(a.sha(a.LAB/x['path'])==x['beforeSha256'] for x in rows),'Production changed during staging')
    print(dict(preparedFiles=len(rows),productionModified=False,gpuStarted=False))
def check_visual():
    c.configure(a.DIGEST);compiled=c.read(c.OUT/'shipping/build.json')
    review=c.read(a.OUT/'isolated-visual-review.json')
    a.require(review['passed'] and review['candidateManifestSha256']==a.DIGEST,'Visual review required')
    expected={}
    for height in (720,1080):
        output=c.OUT/'shipping'/str(height)
        a.require(c.accepted(output,compiled['sha'],height),'Current completed isolated client receipt required')
        for n,h in c.read(output/'originals.json').items():expected[str((output/n).resolve())]=h
    actual={str(Path(row['path']).resolve()):row['sha256'] for row in review['images']}
    a.require(len(review['images'])==6 and actual==expected,'Review must cover exactly six current original images')
    return review
def validated_patch():
    patch=c.read(STAGE/'patch.json')
    a.require(patch['candidateManifestSha256']==a.DIGEST and [r['path'] for r in patch['files']]==FILES,'Patch identity')
    for r in patch['files']:
        for lane,key in [('before','beforeSha256'),('after','afterSha256')]:
            a.require(a.sha(STAGE/lane/r['path'])==r[key],'Staged patch changed')
    return patch

def atomic_write(path,data):
    # Same-directory replacement never exposes a partially written source file.
    fd,name=tempfile.mkstemp(prefix='.'+path.name+'.main417-',dir=path.parent)
    temporary=Path(name)
    try:
        with os.fdopen(fd,'wb') as stream:
            stream.write(data);stream.flush();os.fsync(stream.fileno())
        os.replace(temporary,path)
    finally:
        temporary.unlink(missing_ok=True)

def transaction_state(patch,state,**extra):
    atomic_write(STAGE/'transaction.json',json.dumps(dict(task='MAIN417',state=state,
        patchSha256=a.sha(STAGE/'patch.json'),files=patch['files'],**extra),
        ensure_ascii=False,indent=2).encode('utf-8'))

def restore_before(patch):
    # Check the entire set first. Never overwrite intervening user/author edits.
    for r in patch['files']:
        p=a.LAB/r['path']
        a.require(p.is_file() and a.sha(p) in (r['beforeSha256'],r['afterSha256']),
            'Recovery conflict; no files restored: '+r['path'])
    for r in patch['files']:
        p=a.LAB/r['path']
        if a.sha(p)==r['afterSha256']:
            atomic_write(p,(STAGE/'before'/r['path']).read_bytes())
    a.require(all(a.sha(a.LAB/r['path'])==r['beforeSha256'] for r in patch['files']),
        'Baseline restoration incomplete')

def recover():
    patch=validated_patch();state=c.read(STAGE/'transaction.json')
    a.require(state['patchSha256']==a.sha(STAGE/'patch.json') and state['files']==patch['files'],
        'Recovery journal identity changed')
    a.require(state['state'] in ('applying','rollback_failed'),'No interrupted integration to recover')
    # A success receipt is the commit point, including interruption immediately
    # after writing it. Do not silently roll back a completed integration.
    a.require(not (STAGE/'applied.json').exists(),'Committed integration retained; recovery refused')
    restore_before(patch)
    transaction_state(patch,'rolled_back',recovered=True)
    print('Interrupted integration restored to the four verified baseline files.')

def apply():
    check_visual();patch=validated_patch()
    a.require(not (STAGE/'applied.json').exists(),'Existing successful integration retained')
    if (STAGE/'transaction.json').exists():
        state=c.read(STAGE/'transaction.json')
        a.require(state['state']=='rolled_back' and state['patchSha256']==a.sha(STAGE/'patch.json'),
            'Unfinished integration; inspect and run recover first')
    for r in patch['files']:
        a.require(a.sha(a.LAB/r['path'])==r['beforeSha256'],'Production patch conflict: '+r['path'])
    transaction_state(patch,'applying')
    try:
        for r in patch['files']:
            p=a.LAB/r['path']
            a.require(a.sha(p)==r['beforeSha256'],'Source changed during integration: '+r['path'])
            atomic_write(p,(STAGE/'after'/r['path']).read_bytes())
        a.require(all(a.sha(a.LAB/r['path'])==r['afterSha256'] for r in patch['files']),
            'Integrated source verification failed')
        atomic_write(STAGE/'applied.json',json.dumps(dict(task='MAIN417',applied=True,
            files=patch['files'],desktopUpdated=False),ensure_ascii=False,indent=2).encode('utf-8'))
    except BaseException as original:
        if (STAGE/'applied.json').exists():
            committed=c.read(STAGE/'applied.json')
            a.require(committed.get('applied') is True and committed.get('files')==patch['files'] and
                all(a.sha(a.LAB/r['path'])==r['afterSha256'] for r in patch['files']),
                'Commit receipt conflict; preserve files for inspection')
            transaction_state(patch,'committed',interruptedAfterCommit=True)
            raise
        try:
            restore_before(patch)
            transaction_state(patch,'rolled_back',cause=type(original).__name__)
        except BaseException as rollback:
            transaction_state(patch,'rollback_failed',cause=type(original).__name__,recoveryError=str(rollback))
            raise RuntimeError('Integration interrupted; preserved journal requires recovery') from original
        raise
    transaction_state(patch,'committed')
    print('Four reviewed integration files applied; ordinary-client release still required.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','apply','recover']);o=p.parse_args()
    {'prepare':prepare,'apply':apply,'recover':recover}[o.action]()
