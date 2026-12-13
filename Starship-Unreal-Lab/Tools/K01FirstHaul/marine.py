"""Surface coverage at one fixed epoch on W01, retained in system coordinates."""
import tempfile,os,subprocess,shutil
from pathlib import Path
from PIL import Image
from orbit_verify import VS,SDK,SET
from isolate import HERE,LAB,OUT,digest,load,store
source=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-01-system-foundation-v1/staging-p0/textures/T_W01_agri_world_clouds.png'
truth='9c1c05072b30f6dc549e64932c31e0688bca3c0a9478cd42814234bf9551c9b7'
def make():
    from hashlib import sha256
    assert digest(source)==truth
    code=HERE/'marine.inl'
    tag=sha256((digest(code)+digest(HERE/'marine.py')+truth).encode()).hexdigest()
    cache=OUT/'air-cells'
    cache.mkdir(exist_ok=True)
    done=cache/(tag+'.png')
    log=cache/(tag+'.json')
    if log.exists() and done.is_file():
        assert digest(done)==load(log)['field']
        return done
    assert shutil.disk_usage(OUT).free>4*1024**3
    with tempfile.TemporaryDirectory(prefix='ZG-Fronts-')as temp:
        d=Path(temp).resolve()
        env=dict(os.environ)
        env['INCLUDE']=';'.join([str(VS/'include')]+[str(SDK/'Include'/SET/k) for k in ['ucrt','um','shared']])
        env['LIB']=';'.join([str(VS/'lib/x64')]+[str(SDK/'Lib'/SET/k/'x64') for k in ['ucrt','um']])
        cl=VS/'bin/Hostx64/x64/cl.exe'
        env['PATH']=str(cl.parent)+';'+env['PATH']
        (d/'world01.bin').write_bytes(Image.open(source).convert('L').tobytes())
        (d/'layer.cpp').write_bytes(code.read_bytes())
        for cmd in ([cl,'/nologo','/std:c++20','/O2','/EHsc','/utf-8','layer.cpp','/Fe:fronts.exe'],[d/'fronts.exe']):
            p=subprocess.run(cmd,cwd=d,creationflags=subprocess.CREATE_NO_WINDOW,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=170)
            if p.returncode:raise RuntimeError(p.stdout.decode('utf8','replace')[-1340:])
        w,h=8192,4096
        image=Image.frombytes('RGB',(w,h),(d/'cloudfield.bin').read_bytes())
        assert image.getextrema()[0][1]>206
        image.save(done,compress_level=1)
        store(log,dict(inputs=tag,authorClouds=truth,field=digest(done),size=[w,h],ranges=image.getextrema()))
    return done
if __name__=='__main__':print(make())
