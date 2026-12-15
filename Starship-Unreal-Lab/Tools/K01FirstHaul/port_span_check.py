"""Build the exact C++ timing function used by the pilot and the physical display."""
from pathlib import Path
import os,sys,subprocess,tempfile,json,math
import numpy as np
from isolate import OUT,HERE,store,digest
from orbit_verify import VS,SDK,SET
from sailing_envelope import FRAME,ORIGIN

def main():
    driver=r"""
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <cassert>
#include "port_span.inl"
int main(int Count,char** Args){
    assert(Count==2);
    double D=atof(Args[1]),H=15.+D/2.5e9;
    auto span=[=](double t){return FPortSpan::Read(t,H,D);};
    double dv=0.,da=0.,peak=0.,last=-1.;
    const double h=.000005;
    for(int i=0;i<=100000;++i){
        const double u=i/100000.;
        auto s=span(u);
        assert(s.Fraction>=last&&s.Fraction>=0.&&s.Fraction<=1.&&s.Rate>=0.);
        if(i==0||i==100000)assert(s.Fraction==u&&s.Rate==0.&&s.Slope==0.);
        last=s.Fraction;peak=fmax(peak,s.Rate);
        if(i>0&&i<100000){
            auto a=span(u-h),b=span(u+h);
            dv=fmax(dv,fabs(s.Rate-(b.Fraction-a.Fraction)/(2*h)));
            da=fmax(da,fabs(s.Slope-(b.Rate-a.Rate)/(2*h)));
        }
        const auto r=span(1.-u);
        assert(fabs(s.Fraction+r.Fraction-1.)<1.e-11&&fabs(s.Rate-r.Rate)<1.e-11&&fabs(s.Slope+r.Slope)<1.e-9);
    }
    assert(dv<1.e-7&&da<1.e-6&&fabs(FPortSpan::Peak(H,D)-peak)<1.e-11);
    printf("%.15g %.15g %.15g %.15g\n",H,peak*D/H,dv,da);
    for(int i=0;i<=int(H*30.);i++){
        const double x=(i/60.)/H;
        printf("%.15g %.15g\n",span(x).Fraction*D,D*x*x*x*(10+x*(-15+6*x)));
    }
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
        report=dict(hash=digest(HERE/'port_span.inl'),samplesPerSpan=100001,routes={})
        for n,g in (('relay',[290.,-26.,6.]),('meadow',[234.,0.,198.])):
            a=ORIGIN['haven']+FRAME['haven'].T@g
            b=ORIGIN[n]+FRAME[n][0]*5e4
            length=np.linalg.norm(b-a)
            p=subprocess.run([tmp/'clock.exe',str(length)],**opts)
            if p.returncode:raise ValueError(p.stdout[-400:])
            data=p.stdout.splitlines()
            H,peak,dv,da=map(float,data[0].split())
            frames=np.array([list(map(float,x.split())) for x in data[1:]])
            assert 15.<H<25. and 90.<frames[30,0]<210.
            to=np.linalg.norm((b-ORIGIN[n])+(a-b)*frames[:,0:1]/length,axis=1)
            near=np.linalg.norm((a-ORIGIN['haven'])+(b-a)*frames[:,0:1]/length,axis=1)
            # Chronology from launch to vanishing, destination to release.
            def times(v):
                return [round(int(np.count_nonzero(v<k))/60,3) for k in (1.2e6,300000,80000)]
            report['routes'][n]=dict(distance=length,seconds=H,peakMps=peak,dRate=dv,dSlope=da,
                firstHalfSecondMetres=frames[30].round(3).tolist(),departureSight=times(near),
                arrivalSight=times(to),last200kmArrival=float(np.count_nonzero(to<200000)/60))
            assert times(to)[2]>1. and times(near)[2]>1.
    store(OUT/'port-span.json',report)
    print(report)
if __name__=='__main__':main()
