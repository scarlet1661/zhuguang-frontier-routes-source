"""Cook a versioned material alongside production, retaining its albedo and sky."""
import tempfile, time, ctypes, shutil
from pathlib import Path
from PIL import Image
from station_cook import HERE, OUT, baseline, digest, store, load, packed, acceptance_session, reserve
import marine
name='pakchunk987-Windows'
before=HERE.parent/'World276/Reference.hlsl'
def inputs():
    scripts=['ocean_editor.py','ocean_cook.py','daybreak.inl','marine.py','marine.inl']
    return {**{k:digest(HERE/k) for k in scripts},'production':digest(before),'coverage':marine.truth}

def cook(tmp,dest):
    field=marine.make()
    baseline.OUT=tmp
    h=baseline.private_host()
    etc=h.host
    h.env.update(FH_ORBIT_AIR=str(etc),PYTHONDONTWRITEBYTECODE='1')
    ini=etc/'Config/DefaultGame.ini'
    ini.write_text(ini.read_text().replace('/Game/K01HelmNative','/Game/FirstHaulOcean'),encoding='utf-8')
    Image.new('RGB',(4,4),(32,38,41)).save(etc/'T_Shelf.png')
    Image.new('L',(4,4),0).save(etc/'T_Frost.png')
    shutil.copyfile(field,etc/'T_Advection.png')
    shader=before.read_text('utf8')
    pos=shader.index('if(selected==0){')
    shader=shader[:pos]+(HERE/'daybreak.inl').read_text('utf8')
    # Scalar angles are computed in one expression, as in the original cube pass.
    (etc/'Reference.hlsl').write_text(shader,encoding='utf8')
    objects={'T_Shelf','T_Frost','T_Advection','M_Orbit'}
    h.run('sky',[h.engine,h.project,'-run=pythonscript',f'-script={HERE/"ocean_editor.py"}','-NoShaderCompile',*h.flags])
    assert (etc/'imported.ok').read_text()=='Orbit'
    h.run('cook',[h.engine,h.project,'-run=cook','-targetplatform=Windows','-NoZenStore','-unversioned',*h.flags])
    with (tmp/'logs/cook.log').open(encoding='utf8',errors='replace') as f:
        for line in f:
            if 'Error:' in line or 'Failed to compile Material' in line or ('M_Orbit' in line and 'Default Material' in line):
                raise ValueError(line[:334])
    path=etc/'Saved/Cooked/Windows/K01Native/Content/FirstHaulOcean'
    files=sorted(p for p in path.glob('*') if p.is_file())
    assert {x.stem for x in files if x.suffix=='.uasset'}==objects
    out=packed(h,tmp,files,name,dest)
    store(dest/'receipt.json',dict(files=out,inputs=inputs(),field=digest(field),asset='/Game/FirstHaulOcean/M_Orbit',size=[8192,4096]))
    print(out)

def main():
    import sys
    dest=OUT/'ocean'
    if ctypes.windll.shell32.IsUserAnAdmin():raise RuntimeError('Run as ordinary user')
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    dest.mkdir(parents=True,exist_ok=True)
    receipt=dest/'receipt.json'
    if receipt.exists():
        old=load(receipt)
        if old['inputs']==inputs():
            assert all(digest(dest/k)==h for k,h in old['files'].items())
            print('W01 already verified');return
    assert shutil.disk_usage(OUT).free>15*1024**3
    with acceptance_session(),reserve('cook',timeout=180),tempfile.TemporaryDirectory(prefix='ZG-Blue-') as d:
        tmp=Path(d).resolve()
        try:cook(tmp,dest)
        except BaseException:
            err=[]
            for p in (tmp/'logs').glob('*.log'):
                lines=p.read_text(encoding='utf8',errors='replace').splitlines()
                err.extend(l for l in lines if 'Error:' in l or 'Traceback' in l or 'M_W01_M_Orbit' in l)
            (dest/'issue.txt').write_text('\n'.join(err[-32:]),encoding='utf8')
            raise
        finally:
            for dt in (.3,.6,1.,1.5,3.):
                try:
                    for p in (tmp/'logs').glob('*'):p.unlink(missing_ok=True)
                    break
                except PermissionError:time.sleep(dt)

if __name__=='__main__':main()
