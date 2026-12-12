"""Rebuild the existing ART-WORLD-02 P1 meshes, only, in a disposable editor host."""
from pathlib import Path
import json, shutil, os, sys, ctypes, tempfile, time
from isolate import LAB,HERE,OUT,load,digest,store
sys.path.insert(0,str(LAB/'Tools/K01HelmIntegration/offline'))
import r34_native as baseline
from Workflow.resource_budget import reserve, acceptance_session

ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-02-near-stations-v1/staging-p1'
PACKAGE='6283ac4053e7227b9ca7b6fc6ed08d0a3610f63becaa532df688f996fa7bfae8'
NAME='pakchunk991-Windows'
DEST=OUT/'district'
def packed(host, root, files,name=NAME,dest=DEST):
    cooked=host.host/'Saved/Cooked/Windows'
    meta=cooked/'K01Native/Metadata'
    for listing,virtual in [('io','K01Native'),('pak','WayfarerCandidate')]:
        lines=[f'"{f}" "../../../{virtual}/{f.relative_to(cooked/"K01Native").as_posix()}"' for f in files]
        (root/(listing+'.txt')).write_text('\n'.join(lines)+'\n',encoding='utf-8')
    cmds=root/'commands.txt'
    cmds.write_text(f'-Output="{root/(name+".utoc")}" -ContainerName={name} -ResponseFile="{root/"io.txt"}"\n',encoding='utf-8')
    host.run('district-io',[host.unrealpak,host.project,f"-CreateGlobalContainer={root/'global.utoc'}",
        f'-CookedDirectory={cooked}',f'-Commands={cmds}',f"-ScriptObjects={meta/'scriptobjects.bin'}",
        f"-PackageStoreManifest={meta/'packagestore.manifest'}",'-unattended','-notraceserver'])
    host.run('district-pak',[host.unrealpak,root/(name+'.pak'),f"-Create={root/'pak.txt'}",'-unattended','-notraceserver'])
    out={}
    for ext in ('.pak','.ucas','.utoc'):
        p=name+ext
        out[p]=digest(root/p)
        os.replace(root/p,dest/p)
    return out

def invoke(tmp):
    baseline.OUT=tmp
    host=baseline.private_host()
    path=host.host
    host.env.update(WAYFARER_WORLD269_FIXED='MAIN269',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    proj=load(host.project)
    proj['Plugins'].append(dict(Name='ProceduralMeshComponent',Enabled=True))
    store(host.project,proj)
    ini=path/'Config/DefaultGame.ini'
    ini.write_text(ini.read_text().replace('/Game/K01HelmNative','/Game/World269Ready/Meshes'),encoding='utf-8')
    store(path/'world269-marker.json',dict(task='MAIN269',purpose='FirstHaul'))
    data=path/'Input'
    data.mkdir(exist_ok=True)
    plan=load(ART/'data/assembly.json')
    assert len(plan['units'])==38
    store(data/'plan.json',plan)
    shutil.copyfile(ART/'data/materials.json',data/'materials.json')
    for p in (ART/'textures').glob('*.png'):shutil.copyfile(p,data/p.name)
    for r in plan['units']:
        for layer in r['lods']:
            p=ART/layer['fbx']
            assert digest(p)==layer['fbxSha256']
            shutil.copyfile(p,data/p.name)
    checks={}
    for step in ['native','materials']:
        code=LAB/'Tools'/('World269-'+step+'.py')
        host.run(step,[host.engine,host.project,'-run=pythonscript',f'-script={code}','-NoShaderCompile',*host.flags])
        report=load(path/(('materials-' if step=='materials' else '')+'create-result.json'))
        bad=[x for x in report['checks'] if not x['passed']]
        # MAIN269's raw FBXs omit unused LOD slots and express bounds in
        # site axes. Compare their complete result against the frozen import;
        # require exact *post-assembly* triangles, positions, normals and slots.
        history=OUT.with_name('World269-20261031')
        frozen=Path(load(history/(step+'-run.json'))['evidence'])
        prev=load(frozen/(('materials-' if step=='materials' else '')+'create-result.json'))
        if not report['completed'] or bad!=[x for x in prev['checks'] if not x['passed']] or (step=='materials' and not report['passed']):
            raise RuntimeError(str(report.get('traceback') or bad[:3])[-625:])
        host.run('reload-'+step,[host.engine,host.project,'-run=pythonscript',f'-script={code}','-NoShaderCompile',*host.flags])
        again=load(path/(('materials-' if step=='materials' else '')+'reload-result.json'))
        assert again['completed'] and [x for x in again['checks'] if not x['passed']]==bad
        proof=load(history/'native-independent.json')
        assert proof['passed'] and all(r['passed'] for r in proof['meshes'])
        checked=[]
        for row in plan['units']:
            for part in row['lods']:
                name=(row['unit']+'_ReadyLOD'+str(part['lod'])) if step=='materials' else Path(part['fbx']).stem
                ending=name+'-render.json'
                expected=load(frozen/('reload-'+ending))
                for phase in ('create','reload'):
                    if load(path/(phase+'-'+ending))!=expected:raise ValueError(('native buffer drift',phase,name))
                checked.append(digest(path/('reload-'+ending)))
        assert len(checked)==proof['meshCount']==114
        checks[step]=dict(checks=len(report['checks']),identicalLegacyFindings=len(bad),script=digest(code),
            acceptedBuffers=checked,proof=digest(history/'native-independent.json'))
    host.run('cook',[host.engine,host.project,'-run=cook','-targetplatform=Windows','-NoZenStore','-unversioned',*host.flags])
    with (tmp/'logs/cook.log').open(encoding='utf8',errors='replace') as log:
        for line in log:
            if 'World269' in line and ('Failed to compile' in line or 'Default Material' in line or 'Error:' in line):
                raise RuntimeError(line[:232])
    cooked=path/'Saved/Cooked/Windows/K01Native/Content/World269Ready'
    files=sorted(f for f in cooked.rglob('*') if f.is_file() and f.suffix not in ('.umap','.uexp.map'))
    assets={p.stem for p in files if p.suffix=='.uasset'}
    assert set(r['unit'] for r in plan['units']).issubset(assets),len(assets)
    assert len([a for a in assets if a.startswith('T_W02_')])==3
    hashes=packed(host,tmp,files)
    store(DEST/'receipt.json',dict(package=PACKAGE,files=hashes,checks=checks,assets=sorted(assets),
          stationCoordinates=plan['siteToUnrealCm'],nativeLODs=114,visualUnits=len(plan['units'])))
    print(len(assets),hashes,flush=True)

def main():
    if ctypes.windll.shell32.IsUserAnAdmin():raise RuntimeError('ordinary token only')
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    assert digest(ART/'SHA256SUMS.txt')==PACKAGE
    frozen=load(OUT.with_name('World269-20261031')/'package-before.json')
    assert all(digest(ART/j)==h for j,h in frozen.items())
    if (DEST/'receipt.json').is_file():
        assert all(digest(DEST/k)==h for k,h in load(DEST/'receipt.json')['files'].items())
        print('reusing verified P1');return
    DEST.mkdir(exist_ok=True,parents=True)
    assert shutil.disk_usage(OUT).free>20*1024**3
    with acceptance_session(),reserve('cook',timeout=180),tempfile.TemporaryDirectory(prefix='ZGP1-',ignore_cleanup_errors=True) as d:
        tmp=Path(d).resolve()
        try:invoke(tmp)
        except BaseException:
            out=DEST/'issue.txt'
            tail=[]
            for f in (tmp/'logs').glob('*.log'):
                lines=f.read_text('utf-8',errors='replace').splitlines()
                errs=[l for l in lines if 'Error:' in l or 'Traceback' in l]
                tail.extend([f.name]+(errs[:10] if errs else lines[-4:]))
            for f in (tmp/'host').glob('*result.json'):
                snap=load(f)
                if not snap['passed']:tail.append(str(snap.get('traceback',''))[-420:])
            out.write_text('\n'.join(tail)[-12500:],'utf8')
            raise
        finally:
            # Some child processes briefly keep a log handle after the editor exits.
            for dt in (.25,.5,1.,2.,4.):
                try:
                    for logfile in (tmp/'logs').glob('*.log'):logfile.unlink(missing_ok=True)
                    break
                except PermissionError:time.sleep(dt)
if __name__=='__main__':main()
