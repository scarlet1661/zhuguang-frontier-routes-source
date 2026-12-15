"""Run the shipping height solver at both local origins. Offline checks only."""
from orbit_verify import compile_dump,HERE,OUT
import numpy as np
from pathlib import Path
from terrain_survey import scope
import sys,json,hashlib,math
P=HERE.parents[2]/'交付包/Antigravity-逐光美术/K01-FIRSTHAUL-PITCH-SWEEP'
CHECKER=P/'pitch_check.py'
assert hashlib.sha256(CHECKER.read_bytes()).hexdigest()=='1e98979634298a1417845629b7d0f9ddc7cd5d8b50ea3d51fb71e8597e21e7c2'
sys.path.insert(0,str(P))
from pitch_check import verify

def profiles():
    # Round world state to the actual single precision after each advance.
    # Save file renewals must not need a prior path object or a frame count.
    fill=(HERE/'glideslope.inl').read_text('utf8')
    body=fill+r"""
int main(){
    FILE* out=nullptr;if(fopen_s(&out,"scan.bin","wb")!=0)return 1;
    WFLowFinal::Solution r;
    for(double hz:{15.,30.,60.,90.,120.,144.,240.,24.}){
        for(int mine:{0,1}){
            float base=mine?-650.f:-800.f, goal=mine?-4200.f:-4400.f;
            float A=base+120.f,L=goal+300.f;
            double clock=0.;int n=0;
            auto row=[&](double pitch){
                double data[]{hz,double(mine),clock,goal-L,0.,A-base,pitch};
                if(fwrite(data,sizeof(double),7,out)!=7)std::terminate();
            };
            row(0.);
            while(A>base){
                double dt=hz==24.&&n%89==20?.426:(1./hz);
                if(++n>60000)return 2;
                if(!WFLowFinal::next(0.,A-base,L-goal,120.,300.,4.,180.,20.,dt,r))return 3;
                A=base+r.Above;L=goal+r.Along;clock+=dt;row(r.Pitch);
            }
            if(A!=base||L!=goal)return 4;
        }
    }
    for(auto triple:{V3(0,120,20),V3(0,32,0),V3(.10,60,150),V3(0,60,150.22),V3(0,0,0),V3(0,-1,40)})
        if(WFLowFinal::next(triple.X,triple.Y,triple.Z,120,300,4,180,20,.04,r))return 5;
    if(WFLowFinal::next(0,120,300,120,300,4,0,20,.04,r))return 6;
    return fclose(out);
}"""
    data=np.frombuffer(compile_dump(body),'<f8').reshape(-1,7)
    return data

def obstacle(s):
    return [[x,y,-2.08,b,d,h+1.] for kind,x,y,b,d,h in s['buildings']]

def sweep(mine,path,detail):
    s,a,_=scope(mine);lo=np.array(a['hullMin'])*.01;hi=np.array(a['hullMax'])*.01
    eye=[7.25,0,1.87]
    deck=s['deckM'];pad=[-70,-60,deck-.5,70,60,deck]
    boxes=obstacle(s)
    watch=[[125.,0.,26. if mine else 27.],[125.,0.,8.],[68.,0.,deck],[108.,-89.,4.],[97.,65.,5.]] if detail else []
    # The lower windscreen edge is the limiting part of the central view.
    # This is an optical estimate, not a visibility or occlusion guarantee.
    return verify(path.tolist(),lo.tolist(),hi.tolist(),boxes,pad,eye,watch,np.deg2rad([-8.,39.,3.,22.]).tolist())

def main():
    metrics=[]
    rows=profiles()
    for m in (0,1):
        for hz in sorted(set(rows[:,0])):
            path=rows[(rows[:,0]==hz)&(rows[:,1]==m),2:]
            delta=np.diff(path,axis=0)
            speed=np.linalg.norm(delta[:,1:4],axis=1)/delta[:,0]
            assert np.all(delta[:,0]>0) and np.all(delta[:,1]>=0) and np.all(delta[:,3]<0)
            assert np.all(path[-1,1:]==0.) and np.all(path[path[:,3]<11.,4]==0.)
            assert speed.max()<=20. and path[-1,0]<45.
            result=sweep(m,path,hz==60)
            assert result['passed'] and abs(result['min_pad_m']-.02)<.00001,result['collisions'][:1]
            metrics.append([m,hz,len(path),path[-1,0],speed.max(),result['min_pad_m']])
            if hz==60:
                old=np.array([[0.,-300.,0.,120.,0.],[15.,0.,0.,120.,0.],[45.,0.,0.,0.,0.]])
                time=np.arange(2701)/60.
                old=np.column_stack([np.interp(time,old[:,0],c) for c in old.T])
                previous=sweep(m,old,True)
                for k in [result,previous]:
                    print(m,[round(r['visible_duration_s'],3) for r in k['views']])
                print(metrics[-1])
                assert result['views'][0]['visible_duration_s']>previous['views'][0]['visible_duration_s']+14
                report=dict(profile='pitch on approach / replay, metres',mine=m,estimate='clipped sight cone only; excludes cockpit occlusion and atmospheric contrast',old=previous,new=result,source=hashlib.sha256((HERE/'glideslope.inl').read_bytes()).hexdigest())
                (OUT/'lookout'/('profile-mine.json' if m else 'profile-agri.json')).write_text(json.dumps(report,indent=2),'utf-8')
    print(len(metrics),'glides',round(sum(z[2]for z in metrics)),'poses',min(z[5]for z in metrics),max(z[4]for z in metrics))
    (OUT/'lookout'/'glides.json').write_text(json.dumps(metrics,indent=2),'utf8')
if __name__=='__main__':main()
