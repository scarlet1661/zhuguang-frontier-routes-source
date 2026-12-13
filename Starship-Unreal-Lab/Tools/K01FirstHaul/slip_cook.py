"""Cook one replacement print for the in-world paper stock. No cockpit recook."""
import tempfile, time, ctypes, shutil
from pathlib import Path
from station_cook import HERE, OUT, baseline, digest, store, load, packed, acceptance_session, reserve
dest=OUT/'jobslip'
name='pakchunk994-Windows'

CAPTION='装卸时让开货梯'
def make_print(where):
    # Same physical stock as the old R20 preprinted route slip. Both clamp
    # footprints clear. No lettering tied to a specific ship destination.
    import numpy as np
    from PIL import Image,ImageDraw,ImageFont
    w,h=2160,432
    paper=Image.new('RGB',(w,h),(73,84,78))
    ink=ImageDraw.Draw(paper)
    block=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',209)
    left,top,right,bottom=ink.textbbox((0,0),CAPTION,font=block)
    x=(w+66-left-right)//2
    assert x+left>=335 and x+right<=1870
    ink.text((x,(h-top-bottom)//2),CAPTION,font=block,fill=(12,18,19))
    for i in (0,1):
        u=196+i*65
        ink.polygon([(u,311),(u+47,311),(u+106,122),(u+59,122)],fill=(65,39,11))
    ink.line([(367,79),(1852,79)],fill=(47,57,52),width=6)
    ink.line([(367,350),(1852,350)],fill=(47,57,52),width=6)
    rng=np.random.default_rng(994)
    fib=rng.normal(0,1.65,(h,w,1))
    pixels=np.rint(np.asarray(paper)+fib).clip(0,255).astype('uint8')
    Image.fromarray(pixels).resize((2048,512),Image.Resampling.LANCZOS).save(where)

def inputs():
    return {k:digest(HERE/k) for k in ('slip_editor.py','slip_cook.py')}

def cook(tmp):
    baseline.OUT=tmp
    h=baseline.private_host()
    etc=h.host
    h.env.update(FIRST_HAUL_SLIP=str(etc),PYTHONDONTWRITEBYTECODE='1')
    ini=etc/'Config/DefaultGame.ini'
    ini.write_text(ini.read_text().replace('/Game/K01HelmNative','/Game/FirstHaulSlip'),encoding='utf-8')
    assert 'r.Velocity.TemporalResponsiveness.Supported=1' in (etc/'Config/DefaultEngine.ini').read_text()
    (etc/'IsolatedSlip').write_text('994')
    make_print(etc/'T_DeckClear.png')
    h.run('jobslip',[h.engine,h.project,'-run=pythonscript',f'-script={HERE/"slip_editor.py"}','-NoShaderCompile',*h.flags])
    assert (etc/'slip.ok').read_text()=='T_DeckClear'
    h.run('cook',[h.engine,h.project,'-run=cook','-targetplatform=Windows','-NoZenStore','-unversioned',*h.flags])
    with (tmp/'logs/cook.log').open(encoding='utf8',errors='replace') as f:
        for line in f:
            if 'Error:' in line or 'Failed to compile Material' in line or ('DeckClear' in line and 'Default Material' in line):
                raise ValueError(line[:334])
    path=etc/'Saved/Cooked/Windows/K01Native/Content/FirstHaulSlip'
    files=sorted(p for p in path.glob('*') if p.is_file())
    assert {x.stem for x in files if x.suffix=='.uasset'}=={'T_DeckClear'}
    out=packed(h,tmp,files,name,dest)
    store(dest/'receipt.json',dict(files=out,inputs=inputs(),caption=CAPTION,asset='/Game/FirstHaulSlip/T_DeckClear'))
    print(out)

def main():
    if ctypes.windll.shell32.IsUserAnAdmin():raise RuntimeError('Run as ordinary user')
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    dest.mkdir(parents=True,exist_ok=True)
    receipt=dest/'receipt.json'
    if receipt.exists():
        old=load(receipt)
        if old['inputs']==inputs() and old['caption']==CAPTION:
            assert all(digest(dest/k)==h for k,h in old['files'].items())
            print('Stock verified');return
    assert shutil.disk_usage(OUT).free>15*1024**3
    with acceptance_session(),reserve('cook',timeout=180),tempfile.TemporaryDirectory(prefix='ZGPaper-') as d:
        tmp=Path(d).resolve()
        try:cook(tmp)
        except BaseException:
            err=[]
            for p in (tmp/'logs').glob('*.log'):
                lines=p.read_text(encoding='utf8',errors='replace').splitlines()
                err.extend(l for l in lines if 'Error:' in l or 'Traceback' in l or 'T_DeckClear' in l)
            (dest/'issue.txt').write_text('\n'.join(err[-32:]),encoding='utf8')
            raise
        finally:
            for dt in (.3,.6,1.,1.5,3.):
                try:
                    for p in (tmp/'logs').glob('*'):p.unlink(missing_ok=True)
                    break
                except PermissionError:time.sleep(dt)

if __name__=='__main__':main()
