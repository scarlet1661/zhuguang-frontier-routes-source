"""Isolate the shared timing polynomial. Test observed derivatives, monotonicity and the merge."""
from pathlib import Path
import os,sys,subprocess,tempfile,json,math
from isolate import OUT,HERE,store,digest
from orbit_verify import VS,SDK,SET

def main():
    driver=r"""
#include <cstdio>
#include <cmath>
#include <cassert>
#include "material_clock.inl"
int main(){
    double vr=0.,ar=0.,lo=1.,hi=0.;
    const double h=.0001;
    for(int i=0;i<=22000;++i){
        const double s=i*.001;
        const auto a=FHarbourClock::Read(s,2.);
        assert(a.Rate>=.25&&a.Rate<=1.&&a.At>=0.&&a.At<=20.);
        if(s>=8.)assert(a.At==s-2.&&a.Slope==0.&&a.Rate==1.);
        if(i==0)assert(a.At==0.);
        if(i){
            const auto b=FHarbourClock::Read(s-h,2.),c=FHarbourClock::Read(s+h,2.);
            assert(a.At>b.At&&a.At<c.At);
            vr=fmax(vr,fabs((c.At-b.At)/(2*h)-a.Rate));
            ar=fmax(ar,fabs((c.Rate-b.Rate)/(2*h)-a.Slope));
        }
        lo=fmin(lo,a.Rate);hi=fmax(hi,a.Rate);
    }
    assert(vr<1.e-9&&ar<1.e-6);
    printf("%.15g %.15g %.15g %.15g\n",lo,hi,vr,ar);
}
"""
    with tempfile.TemporaryDirectory(prefix='clock-',dir=OUT) as d:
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
        lo,hi,vr,ar=map(float,p.stdout.split())
    report=dict(hash=digest(HERE/'material_clock.inl'),samples=22001,rate=[lo,hi],
        derivativeMaxError=vr,accelerationMaxError=ar,domain='seconds from material boundary through handover')
    store(OUT/'arrival-clock.json',report)
    print(report)
if __name__=='__main__':main()
