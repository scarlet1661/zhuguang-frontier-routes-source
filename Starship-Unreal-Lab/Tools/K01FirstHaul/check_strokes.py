"""Measure the time mapping compiled from the exact production lift source."""
from pathlib import Path
import os,sys,subprocess,tempfile
from isolate import OUT,HERE,store,digest
from orbit_verify import VS,SDK,SET

def check():
    target=OUT
    driver=r"""
#include <cassert>
#include <cstdio>
#include <cmath>
#include <algorithm>
#include "carrier_motion.inl"
int main(){
    float cuts[]={4.9f,6.1f,6.7f,8.5f,9.5f,9.8f};
    float u=0.f,last=0.f;
    int n=0;
    for(int k=0;k<5;k++){
        float a=cuts[k],b=cuts[k+1];
        assert(DockDrive(a)==a&&DockDrive(b)==b);
        for(int i=0;i<=5000;i++){
            float x=a+(b-a)*i/5000.f,y=DockDrive(x);
            assert(y>=last&&y<=b&&y>=a);
            assert(fabs((y-a)+(DockDrive(b-(x-a))-b))<4e-6);
            u=std::max(u,fabsf(y-x));last=y;++n;
        }
    }
    for(float x:{-6.7f,-3.7f,-2.f,.7f,4.f,10.2f,10.9f})assert(DockDrive(x)==x);
    for(float sign:{-1.f,1.f}){
        assert(!IsScalePickup(6.44f,17.5f,90.f*sign,1.85f*sign));
        assert(!IsScalePickup(17.5f,17.5f,90.f*sign,0.f));
        assert(!IsScalePickup(17.5f,17.5f,0.f,1.85f*sign));
        assert(IsScalePickup(17.5f,17.5f,90.f*sign,1.85f*sign));
    }
    printf("%d %.7f %.7f %.7f %.7f %.7f\n",n,u,1.635f/1.2f,
           (DockDrive(4.9f+1.f/60)-4.9f)*60*1.635f/1.2f,
           2.50f,(1.f-DockStroke(1.f-1.f/60/4,.24f))*60*10);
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
        p=subprocess.run([tmp/'clock.exe'],check=True,**opts)
        pts,delta,oldrise,rise,oldstop,stop=map(float,p.stdout.split())
        assert pts==25005 and delta<.17 and 0<rise<.06 and 0<stop<.02
        data=dict(samples=int(pts),maxClockOffset=delta,firstLiftStepMps=[oldrise,rise],endOfReturnMps=[oldstop,stop],
            code=digest(HERE/'carrier_motion.inl'),meaning='60 Hz, 10m park, 1.635m lift, production clock only')
        store(OUT/'cart-motion-153.json',data)
        print(data)
if __name__=='__main__':check()
