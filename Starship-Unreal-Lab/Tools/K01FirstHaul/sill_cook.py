"""Isolated cook of the fixed exterior sill plate and its keyed enamel."""
from pathlib import Path
import os, tempfile, time, ctypes, shutil
from station_cook import HERE, OUT, baseline, digest, store, load, packed, acceptance_session, reserve
dest=OUT/'sill'
name='pakchunk989-Windows'
def inputs():
    return {k:digest(HERE/k) for k in ('sill_editor.py','sill_cook.py','sill_form.py')}


def printwork(where):
    import numpy as np
    from PIL import Image,ImageDraw,ImageFont
    img=Image.new('RGB',(2048,256),(26,39,43))
    d=ImageDraw.Draw(img)
    cream=(239,244,229)
    amber=(246,178,65)
    d.rounded_rectangle((5,5,2042,250),18,outline=(124,137,128),width=3)
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',191)
    for x,ch in [(897,'舷'),(1151,'门')]:
        l,t,r,b=d.textbbox((0,0),ch,font=font)
        d.text((x-(l+r)//2,126-(t+b)//2),ch,font=font,fill=cream)
    # Registration marks on both ends line up with the white door frame.
    for sign in (-1,1):
        x=1024+sign*952
        for radius,color in [(19,(16,27,28)),(16,(184,190,173)),(13,(108,120,119)),(10,(162,164,152))]:
            d.ellipse((x-radius,128-radius,x+radius,128+radius),fill=color)
        d.line([(x-8,131),(x+8,125)],fill=(31,43,41),width=6)
        d.line([(1024+sign*794,127),(1024+sign*456,127)],fill=(99,118,113),width=5)
        d.line([(1024+sign*430,127),(1024+sign*362,127)],fill=amber,width=16)
    noise=np.random.default_rng(989).normal(0,2.1,(256,2048,1))
    Image.fromarray(np.rint(np.asarray(img)+noise).clip(0,255).astype('uint8')).save(where)

def build():
    import subprocess
    exe=Path('C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe')
    dst=dest/'SM_SillOuter.fbx'
    cmd=[str(exe),'-B',str(HERE.parent/'blender_budget.py'),'--background','--factory-startup','--disable-autoexec',
        '--python-exit-code','1','--python',str(HERE/'sill_form.py'),'--',str(dst)]
    subprocess.run(cmd,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    assert dst.is_file() and dst.stat().st_size>10000
def cook(tmp):
    baseline.OUT=tmp
    h=baseline.private_host()
    etc=h.host
    h.env.update(FIRST_HAUL_SILL=str(etc),PYTHONDONTWRITEBYTECODE='1')
    ini=etc/'Config/DefaultGame.ini'
    ini.write_text(ini.read_text().replace('/Game/K01HelmNative','/Game/FirstHaulSill'),encoding='utf-8')
    (etc/'IsolatedSill').write_text('989')
    shutil.copyfile(dest/'SM_SillOuter.fbx',etc/'SM_SillOuter.fbx')
    printwork(etc/'T_Sill.png')
    h.run('enamel',[h.engine,h.project,'-run=pythonscript',f'-script={HERE/"sill_editor.py"}','-NoShaderCompile',*h.flags])
    result=load(etc/'sill.ok')
    assert result['asset']=='/Game/FirstHaulSill/SM_SillOuter.SM_SillOuter'
    h.run('cook',[h.engine,h.project,'-run=cook','-targetplatform=Windows','-NoZenStore','-unversioned',*h.flags])
    with (tmp/'logs/cook.log').open(encoding='utf8',errors='replace') as f:
        for line in f:
            if 'Error:' in line or 'Failed to compile Material' in line or ('Sill' in line and 'Default Material' in line):
                raise ValueError(line[:340])
    path=etc/'Saved/Cooked/Windows/K01Native/Content/FirstHaulSill'
    files=sorted(p for p in path.glob('*') if p.is_file())
    assert {x.stem for x in files if x.suffix=='.uasset'}=={'T_Sill','M_Sill','SM_SillOuter'}
    out=packed(h,tmp,files,name,dest)
    store(dest/'receipt.json',dict(files=out,inputs=inputs(),source=digest(dest/'SM_SillOuter.fbx'),**result))
    print(out)

if __name__=='__main__':
    if ctypes.windll.shell32.IsUserAnAdmin():raise RuntimeError('Run as ordinary user')
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    dest.mkdir(parents=True,exist_ok=True)
    receipt=dest/'receipt.json'
    if receipt.exists() and (last:=load(receipt))['inputs']==inputs():
        assert all(digest(dest/k)==h for k,h in last['files'].items())
        assert digest(dest/'SM_SillOuter.fbx')==last['source']
        print('Sill checked')
    else:
        assert shutil.disk_usage(OUT).free>15*1024**3
        build()
        with acceptance_session(),reserve('cook',timeout=180),tempfile.TemporaryDirectory(prefix='ZGEnamel-') as d:
            tmp=Path(d).resolve()
            try:cook(tmp)
            except BaseException:
                errors=[]
                for p in (tmp/'logs').glob('*.log'):
                    lines=p.read_text(encoding='utf8',errors='replace').splitlines()
                    errors.extend(l for l in lines if 'Error:' in l or 'Traceback' in l or 'Sill' in l)
                (dest/'issue.txt').write_text('\n'.join(errors[-18:]),encoding='utf8')
                raise
            finally:
                for dt in (.3,.6,1.,1.5,3.):
                    try:
                        for p in (tmp/'logs').glob('*'):p.unlink(missing_ok=True)
                        break
                    except PermissionError:time.sleep(dt)
