"""Small paired cabin/landing placards, original artwork in a single mipmapped sheet."""
from pathlib import Path
import os, tempfile, time, ctypes, shutil
from station_cook import HERE, OUT, baseline, digest, store, load, packed, acceptance_session, reserve
dest=OUT/'gate'
name='pakchunk995-Windows'
def inputs():
    return {k:digest(HERE/k) for k in ('threshold_editor.py','threshold_cook.py')}

def printwork(where):
    import numpy as np
    from PIL import Image,ImageDraw,ImageFont
    paper=Image.new('RGB',(2048,1024),(34,43,46))
    brush=ImageDraw.Draw(paper)
    brass=(246,178,65)
    pale=(240,242,230)
    def stair(x,y,k,c):
        for i in range(4):
            brush.rectangle([x+i*k,y-(i+1)*k,x+(i+1)*k,y],fill=c)
    def bolt(x,y):
        for r,c in ((15,(110,124,122)),(13,(16,23,27)),(9,(135,136,122))):
            brush.ellipse((x-r,y-r,x+r,y+r),fill=c)
        brush.line([(x-6,y+1),(x+6,y-1)],fill=(17,26,27),width=5)
    stair(306,410,65,brass)
    brush.line([(260,85),(260,211),(368,211)],fill=brass,width=38)
    brush.line([(432,53),(262,211)],fill=brass,width=39)
    brush.line([(684,94),(684,418)],fill=(124,144,139),width=8)
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',352)
    for x,ch in [(1008,'舷'),(1464,'门')]:
        l,t,r,b=brush.textbbox((0,0),ch,font=font)
        brush.text((x-(l+r)//2,252-(t+b)//2),ch,font=font,fill=pale)
    for x in (74,1974):bolt(x,256)
    # A left turn from inside; the unprinted back faces the warehouse.
    brush.rounded_rectangle((0,526,1020,1017),58,fill=brass)
    brace=(34,43,46)
    brush.line([(492,770),(147,770)],fill=brace,width=63)
    brush.line([(315,635),(156,770),(315,905)],fill=brace,width=62,joint='curve')
    stair(562,913,73,brace)
    for x in (56,960):bolt(x,770)
    brush.rectangle((1120,600,1344,820),fill=(96,105,99))
    brush.rectangle((1370,600,1594,820),fill=(20,25,26))
    brush.rectangle((1620,600,1970,820),fill=(173,173,151))
    grain=np.random.default_rng(995).normal(0,2.6,(1024,2048,1))
    Image.fromarray(np.round(np.asarray(paper)+grain).clip(0,255).astype('uint8')).resize((1024,512),Image.Resampling.LANCZOS).save(where)

def cook(tmp):
    baseline.OUT=tmp
    h=baseline.private_host()
    etc=h.host
    h.env.update(FIRST_HAUL_GATE=str(etc),PYTHONDONTWRITEBYTECODE='1')
    ini=etc/'Config/DefaultGame.ini'
    ini.write_text(ini.read_text().replace('/Game/K01HelmNative','/Game/FirstHaulGate'),encoding='utf-8')
    (etc/'IsolatedGate').write_text('995')
    printwork(etc/'T_GateSigns.png')
    h.run('enamel',[h.engine,h.project,'-run=pythonscript',f'-script={HERE/"threshold_editor.py"}','-NoShaderCompile',*h.flags])
    assert (etc/'gate.ok').read_text()=='M_GateEnamel'
    h.run('cook',[h.engine,h.project,'-run=cook','-targetplatform=Windows','-NoZenStore','-unversioned',*h.flags])
    with (tmp/'logs/cook.log').open(encoding='utf8',errors='replace') as f:
        for line in f:
            if 'Error:' in line or 'Failed to compile Material' in line or ('GateEnamel' in line and 'Default Material' in line):
                raise ValueError(line[:340])
    path=etc/'Saved/Cooked/Windows/K01Native/Content/FirstHaulGate'
    files=sorted(p for p in path.glob('*') if p.is_file())
    assert {x.stem for x in files if x.suffix=='.uasset'}=={'T_GateSigns','M_GateEnamel'}
    out=packed(h,tmp,files,name,dest)
    store(dest/'receipt.json',dict(files=out,inputs=inputs(),asset='/Game/FirstHaulGate/M_GateEnamel'))
    print(out)

if __name__=='__main__':
    if ctypes.windll.shell32.IsUserAnAdmin():raise RuntimeError('Run as ordinary user')
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    dest.mkdir(parents=True,exist_ok=True)
    receipt=dest/'receipt.json'
    if receipt.exists() and (last:=load(receipt))['inputs']==inputs():
        assert all(digest(dest/k)==h for k,h in last['files'].items())
        print('Gate checked')
    else:
        assert shutil.disk_usage(OUT).free>15*1024**3
        with acceptance_session(),reserve('cook',timeout=180),tempfile.TemporaryDirectory(prefix='ZGEnamel-') as d:
            tmp=Path(d).resolve()
            try:cook(tmp)
            except BaseException:
                errors=[]
                for p in (tmp/'logs').glob('*.log'):
                    lines=p.read_text(encoding='utf8',errors='replace').splitlines()
                    errors.extend(l for l in lines if 'Error:' in l or 'Traceback' in l or 'GateEnamel' in l)
                (dest/'issue.txt').write_text('\n'.join(errors[-18:]),encoding='utf8')
                raise
            finally:
                for dt in (.3,.6,1.,1.5,3.):
                    try:
                        for p in (tmp/'logs').glob('*'):p.unlink(missing_ok=True)
                        break
                    except PermissionError:time.sleep(dt)
