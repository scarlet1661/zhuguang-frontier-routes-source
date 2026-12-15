"""Fast optical check: actual path samples -> production C++ field -> browser shader."""
from pathlib import Path
import os,sys,subprocess,tempfile,json,math
import numpy as np
from PIL import Image
from isolate import OUT,HERE,store,load,digest
from orbit_verify import VS,SDK,SET
import sail_cook

target=OUT/'lookout'/'wavebench'

def compile_clock(rows):
    driver=r"""
#include <cstdio>
#include <cassert>
#include "sail_motion.inl"
int main(){
    int phase; double t,s,v;
    while(scanf("%d%lf%lf%lf",&phase,&t,&s,&v)==4){
        const auto f=FPassage::At(phase,t,s,v);
        printf("%.8f %.8f %.8f %.8f %.8f\n",f.Coupling,f.Distance,f.Rate,f.Hum,f.Field);
    }
}
"""
    with tempfile.TemporaryDirectory(prefix='clock-',dir=target) as d:
        tmp=Path(d)
        env=dict(os.environ)
        env['INCLUDE']=';'.join([str(VS/'include'),str(HERE)]+[str(SDK/'Include'/SET/k) for k in ('ucrt','um','shared')])
        env['LIB']=';'.join([str(VS/'lib/x64')]+[str(SDK/'Lib'/SET/k/'x64') for k in ('ucrt','um')])
        cl=VS/'bin/Hostx64/x64/cl.exe'
        env['PATH']=str(cl.parent)+';'+env['PATH']
        (tmp/'clock.cpp').write_text(driver,'utf-8')
        opts=dict(cwd=tmp,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS,env=env,
                  stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
        p=subprocess.run([cl,'/nologo','/std:c++20','/O2','/fp:precise','/EHsc','/utf-8','clock.cpp'],**opts)
        if p.returncode:raise ValueError(p.stdout[-450:])
        input_rows='\n'.join('%d %.16g %.16g %.16g'%tuple(row)for row in rows)
        p=subprocess.run([tmp/'clock.exe'],input=input_rows.encode(),check=True,**opts)
        return np.fromstring(p.stdout.decode('ascii'),sep=' ').reshape(len(rows),5)

def basis(s):
    def tri(a,b):
        e=a/np.linalg.norm(a);z=np.cross(e,b);z/=np.linalg.norm(z)
        return np.array([e,np.cross(z,e),z]).T
    o=np.array(s['metres'])
    world=tri([42000000000,1200000000,-9000000000]-o,[55000000000,-2800000000,18000000000]-o)
    ship=tri(s['agri_world'],s['mining_moon'])
    return world@np.diag([1,1,-1])@ship.T

def flight(take):
    shots=[s for s in load(OUT/'tests'/take/'samples.json') if s['qPhase']=='cruise']
    secs=np.array([s['qClock'] for s in shots])
    duration=shots[0]['qDuration']
    t=secs/duration
    pos=np.array([s['scene']['metres'] for s in shots])
    speed=np.array([s['scene']['speed']for s in shots])
    travel=t*t*t*(10.+t*(-15.+6.*t))
    rate=30*t**2*(1-t)**2
    u=np.linalg.lstsq(np.stack([np.ones_like(t),travel],axis=1),pos,rcond=None)[0]
    projection=(pos-u[0])@u[1]/(u[1]@u[1])
    length=np.linalg.norm(u[1])
    err=float(np.max(abs(projection-travel)))
    s_err=float(np.max(abs(rate-speed*duration/length)))
    assert err<1.e-5 and s_err<1.e-4,(err,s_err)
    rows=[(2,a,b,c*duration/length) for a,b,c in zip(t,projection,speed)]
    s=shots[abs(t-.5).argmin()]['scene']
    axes=basis(s)
    assert np.linalg.norm(axes[:,0]-u[1]/length)<2.e-5
    extra=[(1,0,-1,-1),(1,1,-1,-1),(2,0,0,0),(2,1,1,0),(3,0,-1,-1),(3,1,-1,-1)]
    signals=compile_clock(rows+extra+rows[::-1])
    n=len(rows)
    assert np.array_equal(signals[:n],signals[-n:][::-1])
    assert np.array_equal(signals[n+1],signals[n+2]) and np.array_equal(signals[n+3],signals[n+4])
    assert not np.any(signals[n,[0,2,3,4]]) and not np.any(signals[n+5,[0,2,3,4]])
    assert signals.min()>=0 and signals.max()<=1.000001
    assert np.max(abs(signals[:n,1]-projection))<5.e-7
    focus=[int(abs(t-v).argmin())for v in [.002,.18,.31,.4,.5,.58,.68,.83,.98]]
    f=dict(duration=duration,axes=axes.tolist(),shots=[dict(d=secs[i],u=signals[i,:3].tolist()) for i in focus],source=take)
    target.mkdir(exist_ok=True)
    store(target/'profile.json',f)
    print('clock',n,round(length),round(duration,4),err,s_err)

def prepare():
    target.mkdir(exist_ok=True)
    if not(target/'T_W01_Angular.png').is_file():sail_cook.catalogue.prepare(target)
    if not(target/'T_W01_Veil.png').is_file():sail_cook.cirrus.prepare(target,3072)
    sail_cook.light_sheet(target)
    (target/'field.hlsl').write_text(sail_cook.shader(),encoding='utf8')

if __name__=='__main__':
    if '--just-shader' in sys.argv:(target/'field.hlsl').write_text(sail_cook.shader(),encoding='utf8')
    else:
        prepare()
        flight('deliver126')
