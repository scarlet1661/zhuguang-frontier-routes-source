"""Cook the common sheet-metal finish into its own verified chunk."""
from pathlib import Path
import os, tempfile, time, ctypes, shutil
from station_cook import HERE, OUT, baseline, digest, store, load, packed, acceptance_session, reserve
dest=OUT/'plating'
name='pakchunk988-Windows'
def inputs():
    return {k:digest(HERE/k) for k in ('plating_editor.py','plating_cook.py','dock_finish.py')}

from dock_finish import printwork

def cook(tmp):
    baseline.OUT=tmp
    h=baseline.private_host()
    etc=h.host
    h.env.update(FIRST_HAUL_PLATING=str(etc),PYTHONDONTWRITEBYTECODE='1')
    ini=etc/'Config/DefaultGame.ini'
    ini.write_text(ini.read_text().replace('/Game/K01HelmNative','/Game/FirstHaulPlating'),encoding='utf-8')
    (etc/'IsolatedPlating').write_text('988')
    printwork(etc)
    h.run('enamel',[h.engine,h.project,'-run=pythonscript',f'-script={HERE/"plating_editor.py"}','-NoShaderCompile',*h.flags])
    assert (etc/'plating.ok').read_text()=='M_Structural'
    h.run('cook',[h.engine,h.project,'-run=cook','-targetplatform=Windows','-NoZenStore','-unversioned',*h.flags])
    with (tmp/'logs/cook.log').open(encoding='utf8',errors='replace') as f:
        for line in f:
            if 'Error:' in line or 'Failed to compile Material' in line or ('Structural' in line and 'Default Material' in line):
                raise ValueError(line[:340])
    path=etc/'Saved/Cooked/Windows/K01Native/Content/FirstHaulPlating'
    files=sorted(p for p in path.glob('*') if p.is_file())
    assert {x.stem for x in files if x.suffix=='.uasset'}=={'T_Rolled','T_Peel','M_Structural'}
    out=packed(h,tmp,files,name,dest)
    store(dest/'receipt.json',dict(files=out,inputs=inputs(),asset='/Game/FirstHaulPlating/M_Structural'))
    print(out)

if __name__=='__main__':
    if ctypes.windll.shell32.IsUserAnAdmin():raise RuntimeError('Run as ordinary user')
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    dest.mkdir(parents=True,exist_ok=True)
    receipt=dest/'receipt.json'
    if receipt.exists() and (last:=load(receipt))['inputs']==inputs():
        assert all(digest(dest/k)==h for k,h in last['files'].items())
        print('Plating checked')
    else:
        assert shutil.disk_usage(OUT).free>15*1024**3
        with acceptance_session(),reserve('cook',timeout=180),tempfile.TemporaryDirectory(prefix='ZGMilledFinish-') as d:
            tmp=Path(d).resolve()
            try:cook(tmp)
            except BaseException:
                errors=[]
                for p in (tmp/'logs').glob('*.log'):
                    lines=p.read_text(encoding='utf8',errors='replace').splitlines()
                    errors.extend(l for l in lines if 'Error:' in l or 'Traceback' in l or 'Structural' in l)
                (dest/'issue.txt').write_text('\n'.join(errors[-18:]),encoding='utf8')
                raise
            finally:
                for dt in (.3,.6,1.,1.5,3.):
                    try:
                        for p in (tmp/'logs').glob('*'):p.unlink(missing_ok=True)
                        break
                    except PermissionError:time.sleep(dt)
