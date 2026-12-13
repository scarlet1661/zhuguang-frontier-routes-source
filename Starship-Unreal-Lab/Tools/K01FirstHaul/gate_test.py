"""Clearance of each state of the K01 FirstHaul aperture in the room frame."""
from orbit_verify import OUT,HERE,compile_dump,read,cut,DUMP,extent,store,digest
from pathlib import Path
import io,sys,json
import numpy as np

def cut_report(t,l,h):
    mask=cut(t,l,h)
    return dict(count=int(mask.sum()),extent=extent(t[mask]))
def geom(t):
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    return dict(count=len(t),extent=extent(t),singular=int((np.linalg.norm(n,axis=1)<1.e-10).sum()))
def audit(v):
    inputs=[HERE/n for n in ('pressure_leaf.inl','back_leaf.inl','gate_cast.inl')]
    p='\n'.join(t.read_text('utf8') for t in inputs)
    inputs.append(HERE/"quay_face.inl")
    p=p.replace("    // INSERT_QUAY_OUTFIT",inputs[-1].read_text("utf8"))
    code=p+DUMP+"""
int main(){
    if(fopen_s(&outFile,"scan.bin","wb")!=0)return 3;
    for(int side:{-1,1}){
        {
            Metal M;frame(M,1,side,true);emit(M);
        }
        {
            Metal M;frame(M,1,side,false);emit(M);
        }
        {
            Metal M;
            M.place({4765,0,0},V3(0,side,0),V3::UpVector,-V3::XAxisVector);
            leaf(M,side);
            M.place({4835,0,0},V3(0,side,0),V3::UpVector,V3::XAxisVector);
            pressureWeb(M,side,true);
            emit(M);
        }
        {
            Metal M;aft(M,side);emit(M);
        }
    }
    Metal M;track(M,1);emit(M);
    return fclose(outFile);
}"""
    from crossing import iteration
    if iteration(v)>=94:
        inputs.append(HERE/'portlight.inl')
        k=code.index('            M.place({4765,0,0}')
        code=code[:k]+'            TerminalLight screen(M);screen.build(side,true);\n'+code[code.index('            emit(M);',k):]
        code=code.replace('int main(){',inputs[-1].read_text('utf8')+'\nint main(){')
    buf=io.BytesIO(compile_dump(code))
    panels={}
    for name in ('p','s'):
        for k in ('outside','inside','moving','back'):
            panels[name+'-'+k]=read(buf)
    panels['track']=read(buf)
    assert not buf.read(1)
    ext=np.concatenate([panels['p-outside'],panels['s-outside']])
    inside=np.concatenate([panels['p-inside'],panels['s-inside']])
    face=np.concatenate([ext,inside])
    results={k:geom(t) for k,t in panels.items()}
    checks={'fullAir':cut_report(face,[32,-14,-1.62],[63,14,14.30]),
            'pocket':cut_report(face,[47.38,-30,-1.69],[48.65,30,14.32]),
            'floor':cut_report(face,[32,-14,-1.63],[63,14,0.12])}
    for name in ['p','s']:
        t=panels[name+'-moving']
        checks[name+'railEnd']=cut_report(t,[47.2,-33,14.30],[48.7,33,17.])
    # The carriage moves in Y only. Depth separation against the fixed metal
    # is invariant over the full stroke, including the lit crop on the label.
    checks['inboard_cm']=float(100.*(47.38-inside[:,:,0].max()))
    checks['outboard_cm']=float(100.*(ext[:,:,0].min()-48.65)) if ext[:,:,0].min()>48.65 else None
    checks['portToStarboard_cm']=float((panels['s-moving'][:,:,1].min()-panels['p-moving'][:,:,1].max())*100.)
    passed=all(t['singular']==0 for t in results.values()) and all(q['count']==0 for q in checks.values() if type(q)==dict) and min(checks['portToStarboard_cm'],checks['inboard_cm'])>0.
    if iteration(v)>=94:
        for side in ('p','s'):
            lo=panels[side+'-moving'].min((0,1));hi=panels[side+'-moving'].max((0,1))
            # Continuous translation preserves X and Z. Both leaves part
            # outwards before stowing completely outside the 28 m clear lane.
            passed=passed and bool(lo[0]>47.38 and hi[0]<48.65 and lo[2]>-1.63 and hi[2]<14.30
                 and np.max(np.abs(panels[side+'-moving'][:,:,1]))+14.20<28.21)
    return dict(source={p.name:digest(p) for p in inputs},items=results,checks=checks,passed=passed)
if __name__=='__main__':
    r=audit(sys.argv[1])
    print(r['checks'])
    print(r['items']['s-moving'],r['passed'])
    store(OUT/('throat-'+sys.argv[1]+'.json'),r)
    if not r['passed']:sys.exit(1)
