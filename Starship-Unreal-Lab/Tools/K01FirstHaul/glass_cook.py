"""Cook a single isolated instrument material with no import of cockpit assets."""
import tempfile, time, ctypes, shutil
from pathlib import Path
from station_cook import HERE, OUT, baseline, digest, store, load, packed, acceptance_session, reserve
dest=OUT/'readout'
name='pakchunk993-Windows'

def inputs():
    return {k:digest(HERE/k) for k in ('glass_editor.py','glass_cook.py')}

def cook(tmp):
    baseline.OUT=tmp
    h=baseline.private_host()
    etc=h.host
    h.env.update(FIRST_HAUL_GLASS=str(etc),PYTHONDONTWRITEBYTECODE='1')
    ini=etc/'Config/DefaultGame.ini'
    ini.write_text(ini.read_text().replace('/Game/K01HelmNative','/Game/FirstHaulGlass'),encoding='utf-8')
    assert 'r.Velocity.TemporalResponsiveness.Supported=1' in (etc/'Config/DefaultEngine.ini').read_text()
    (etc/'IsolatedGlass').write_text('993')
    h.run('readout',[h.engine,h.project,'-run=pythonscript',f'-script={HERE/"glass_editor.py"}','-NoShaderCompile',*h.flags])
    assert (etc/'glass.ok').read_text()=='M_BridgeDigits'
    h.run('cook',[h.engine,h.project,'-run=cook','-targetplatform=Windows','-NoZenStore','-unversioned',*h.flags])
    with (tmp/'logs/cook.log').open(encoding='utf8',errors='replace') as f:
        for line in f:
            if 'Error:' in line or 'Failed to compile Material' in line or ('BridgeDigits' in line and 'Default Material' in line):
                raise ValueError(line[:334])
    path=etc/'Saved/Cooked/Windows/K01Native/Content/FirstHaulGlass'
    files=sorted(p for p in path.glob('*') if p.is_file())
    assert {x.stem for x in files if x.suffix=='.uasset'}=={'M_BridgeDigits'}
    out=packed(h,tmp,files,name,dest)
    store(dest/'receipt.json',dict(files=out,inputs=inputs(),temporalMask='topStrip',asset='/Game/FirstHaulGlass/M_BridgeDigits'))
    print(out)

def main():
    if ctypes.windll.shell32.IsUserAnAdmin():raise RuntimeError('Run as ordinary user')
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    dest.mkdir(parents=True,exist_ok=True)
    receipt=dest/'receipt.json'
    if receipt.exists():
        old=load(receipt)
        if old['inputs']==inputs() and old['temporalMask']=='topStrip':
            assert all(digest(dest/k)==h for k,h in old['files'].items())
            print('Readout verified');return
    assert shutil.disk_usage(OUT).free>15*1024**3
    with acceptance_session(),reserve('cook',timeout=180),tempfile.TemporaryDirectory(prefix='ZGLCD-') as d:
        tmp=Path(d).resolve()
        try:cook(tmp)
        except BaseException:
            err=[]
            for p in (tmp/'logs').glob('*.log'):
                lines=p.read_text(encoding='utf8',errors='replace').splitlines()
                err.extend(l for l in lines if 'Error:' in l or 'Traceback' in l or 'M_BridgeDigits' in l)
            (dest/'issue.txt').write_text('\n'.join(err[-32:]),encoding='utf8')
            raise
        finally:
            for dt in (.3,.6,1.,1.5,3.):
                try:
                    for p in (tmp/'logs').glob('*'):p.unlink(missing_ok=True)
                    break
                except PermissionError:time.sleep(dt)

if __name__=='__main__':main()