"""Cook just W01's direction table and additive material. No project asset override."""
import tempfile, time, ctypes, shutil
from pathlib import Path
from station_cook import HERE, OUT, baseline, digest, store, load, packed, acceptance_session, reserve
from catalogue import prepare, DIGEST
name='pakchunk992-Windows'

def inputs(veil=False):
    scripts=['inertial_field.inl','sky_editor.py','catalogue.py','sky_cook.py']
    if veil:scripts+=['inertial_veil.py','veil.inl']
    return {k:digest(HERE/k) for k in scripts}

def cook(tmp,dest,veil):
    baseline.OUT=tmp
    h=baseline.private_host()
    etc=h.host
    h.env.update(FIRST_HAUL_SKY=str(etc),PYTHONDONTWRITEBYTECODE='1')
    ini=etc/'Config/DefaultGame.ini'
    ini.write_text(ini.read_text().replace('/Game/K01HelmNative','/Game/FirstHaulSky'),encoding='utf-8')
    outcome=prepare(etc)
    store(etc/'OnlyW01.catalogue',outcome)
    shader=(HERE/'inertial_field.inl').read_text(encoding='utf8')
    objects={'T_W01_Angular','M_W01_Angular'}
    if veil:
        import inertial_veil
        outcome.update(inertial_veil.prepare(etc))
        objects.add('T_W01_Veil')
        a=shader.index('float3 colour=')
        b=shader.index('// Finite',a)
        shader=shader[:a]+(HERE/'veil.inl').read_text(encoding='utf8')+'\n'+shader[b:]
    (etc/'field.hlsl').write_text(shader,encoding='utf8')
    h.run('sky',[h.engine,h.project,'-run=pythonscript',f'-script={HERE/"sky_editor.py"}','-NoShaderCompile',*h.flags])
    assert (etc/'imported.ok').read_text()=='W01'
    h.run('cook',[h.engine,h.project,'-run=cook','-targetplatform=Windows','-NoZenStore','-unversioned',*h.flags])
    with (tmp/'logs/cook.log').open(encoding='utf8',errors='replace') as f:
        for line in f:
            if 'Error:' in line or 'Failed to compile Material' in line or ('Angular' in line and 'Default Material' in line):
                raise ValueError(line[:334])
    path=etc/'Saved/Cooked/Windows/K01Native/Content/FirstHaulSky'
    files=sorted(p for p in path.glob('*') if p.is_file())
    assert {x.stem for x in files if x.suffix=='.uasset'}==objects
    out=packed(h,tmp,files,name,dest)
    store(dest/'receipt.json',dict(files=out,inputs=inputs(veil),**outcome))
    print(out,outcome)

def main():
    import sys
    assert sys.argv[1:] in ([],['veil'])
    veil=bool(sys.argv[1:])
    dest=OUT/('orbitsky' if veil else 'sky')
    if ctypes.windll.shell32.IsUserAnAdmin():raise RuntimeError('Run as ordinary user')
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    dest.mkdir(parents=True,exist_ok=True)
    receipt=dest/'receipt.json'
    if receipt.exists():
        old=load(receipt)
        if old['inputs']==inputs(veil) and old['catalog']==DIGEST:
            assert all(digest(dest/k)==h for k,h in old['files'].items())
            print('W01 already verified');return
    assert shutil.disk_usage(OUT).free>15*1024**3
    with acceptance_session(),reserve('cook',timeout=180),tempfile.TemporaryDirectory(prefix='ZGStar-') as d:
        tmp=Path(d).resolve()
        try:cook(tmp,dest,veil)
        except BaseException:
            err=[]
            for p in (tmp/'logs').glob('*.log'):
                lines=p.read_text(encoding='utf8',errors='replace').splitlines()
                err.extend(l for l in lines if 'Error:' in l or 'Traceback' in l or 'M_W01_Angular' in l)
            (dest/'issue.txt').write_text('\n'.join(err[-32:]),encoding='utf8')
            raise
        finally:
            for dt in (.3,.6,1.,1.5,3.):
                try:
                    for p in (tmp/'logs').glob('*'):p.unlink(missing_ok=True)
                    break
                except PermissionError:time.sleep(dt)

if __name__=='__main__':main()
