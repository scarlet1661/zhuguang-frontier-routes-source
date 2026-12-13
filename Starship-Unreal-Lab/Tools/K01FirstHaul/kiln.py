"""Single-material cooks for the private first-haul test and release roots."""
import ctypes, tempfile, shutil, time
from pathlib import Path
from station_cook import HERE, OUT, baseline, digest, store, load, packed, acceptance_session, reserve

def issue(target,chunk,folder,envvar,inputs,setup,assets,summary):
    if ctypes.windll.shell32.IsUserAnAdmin():raise RuntimeError('Run as ordinary user')
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    dest=OUT/target
    dest.mkdir(parents=True,exist_ok=True)
    r=dest/'receipt.json'
    if r.is_file():
        current=load(r)
        if current['inputs']==inputs():
            for k,h in current['files'].items():assert digest(dest/k)==h
            print('Verified',target);return
        raise ValueError('Use a separate name for a revised material '+target)
    assert shutil.disk_usage(OUT).free>15*1024**3
    with acceptance_session(),reserve('cook',timeout=180),tempfile.TemporaryDirectory(prefix='ZGMaterial-') as d:
        tmp=baseline.OUT=Path(d).resolve()
        try:
            h=baseline.private_host()
            etc=h.host
            h.env.update({envvar:str(etc),'PYTHONDONTWRITEBYTECODE':'1'})
            ini=etc/'Config/DefaultGame.ini'
            ini.write_text(ini.read_text().replace('/Game/K01HelmNative','/Game/'+folder),encoding='utf8')
            script=setup(etc)
            assert script.is_file() and script.resolve().is_relative_to(tmp)
            h.run('material',[h.engine,h.project,'-run=pythonscript',f'-script={script}','-NoShaderCompile',*h.flags])
            h.run('cook',[h.engine,h.project,'-run=cook','-targetplatform=Windows','-NoZenStore','-unversioned',*h.flags])
            with (tmp/'logs/cook.log').open(encoding='utf8',errors='replace') as f:
                for line in f:
                    if 'Error:' in line or 'Failed to compile Material' in line or any(x in line and 'Default Material' in line for x in assets):
                        raise ValueError(line[:296])
            path=etc/'Saved/Cooked/Windows/K01Native/Content'/folder
            files=sorted(p for p in path.glob('*') if p.is_file())
            assert {x.stem for x in files if x.suffix=='.uasset'}==set(assets)
            out=packed(h,tmp,files,'pakchunk%d-Windows'%chunk,dest)
            store(r,dict(files=out,inputs=inputs(),**summary))
            print(out)
        except BaseException:
            errors=[]
            for p in (tmp/'logs').glob('*.log'):
                lines=p.read_text(encoding='utf8',errors='replace').splitlines()
                errors.extend(l for l in lines if 'Error:' in l or 'Traceback' in l or 'Material' in l and 'failed' in l.lower())
            (dest/'issue.txt').write_text('\n'.join(errors[-22:]),encoding='utf8')
            raise
        finally:
            for dt in (.3,.6,1.,1.5,3.):
                try:
                    for p in (tmp/'logs').glob('*'):p.unlink(missing_ok=True)
                    break
                except PermissionError:time.sleep(dt)
