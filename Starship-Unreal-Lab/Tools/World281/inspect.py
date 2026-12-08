"""Independent package checks; no rebuild and no writes to the author tree."""
import sys,math,json
import numpy as np
from verify import LAB,OUT,PKG,ART,WORK,R,W
sys.path.insert(0,str(ART/'staging-p0/source'))
import fbx_raw as FR

def height(V,F,q):
    t=V[F];a=t[:,0,:2];u=t[:,1,:2]-a;v=t[:,2,:2]-a;d=np.asarray(q)-a
    det=u[:,0]*v[:,1]-u[:,1]*v[:,0];nz=np.abs(det)>1e-12
    s=np.full(len(F),-10.);w=s.copy();s[nz]=(d[nz,0]*v[nz,1]-d[nz,1]*v[nz,0])/det[nz];w[nz]=(u[nz,0]*d[nz,1]-u[nz,1]*d[nz,0])/det[nz]
    hit=nz&(s>=-1e-10)&(w>=-1e-10)&(s+w<=1+1e-10);assert hit.any()
    hs=t[hit,0,2]+s[hit]*(t[hit,1,2]-t[hit,0,2])+w[hit]*(t[hit,2,2]-t[hit,0,2]);assert np.ptp(hs)<1e-6
    return dict(zM=float(hs[0]),triangles=np.flatnonzero(hit).tolist())

def main():
    author=R(OUT/'author-rerun.json');assert all(s['ok'] for s in author['steps'])
    cfg=lambda r:{(c['hfovDeg'],c['widthPx'],c['lod'],c['evaluatedAt']):c for c in r['configs']}
    a=cfg(R(PKG/'reports/switch-check.json'));b=cfg(R(WORK/'reports/switch-check.json'))
    assert len(a)==24 and set(a)==set(b)
    assert all(a[k]['maxPx']==b[k]['maxPx'] and a[k]['maxPx']<=1 for k in a)
    fj=R(OUT/'author-rerun-far-jump.json');fa=R(PKG/'reports/far-jump.json')
    slots={(h,w,s) for h in (42.,52.,76.) for w in (1280,1920) for s in ('1.00 x','1.10 x')}
    for lod in ('LOD1','LOD2'):
        rows=fj['lods'][lod]['setups'];assert len(rows)==12 and {(r['hfovDeg'],r['widthPx'],r['at']) for r in rows}==slots
        assert rows==fa['lods'][lod]['setups'] and fj['lods'][lod]['allWithin1px']
        assert all(max(r['projectedPx'],r['skylinePx'])<=1 for r in rows)
    q=(-236.5,349.5);p0=FR.model_mesh(str(ART/'staging-p0/fbx/SM_W03_Near_NW.fbx'),'SM_W03_Near_NW');v=np.array(p0['vertices']);v=np.c_[-v[:,1],v[:,0],v[:,2]]
    samples={'P0':height(v,np.array(p0['polygons']),q)}
    for lod in range(3):
        for name,path in [('candidate',WORK),('run09',ART/'trial-p1-terrain/run-09')]:
            z=np.load(path/f'lod{lod}/mesh/SM_W03_Near_NW.npz');samples[f'{name}LOD{lod}']=height(z['V'],z['F'],q)
    W(OUT/'dam-foot-samples.json',samples)
    ground=float(np.float32(-2.105))
    assert all(samples[f'candidateLOD{i}']['zM']==samples[f'run09LOD{i}']['zM'] for i in range(3))
    # The supplied claim has four decimal places in metres, not bitwise identity
    # across P0 and its three independently simplified LODs (difference ~25um).
    assert all(round(v['zM']-ground,4)==2.1482 for v in samples.values()),samples
    point_delta=samples['P0']['zM']-ground;assert abs(point_delta-2.1482)<.0001
    # Recompute the supplied left-corner pose with UE forward/right/up, independently of the author projection helper.
    pitch,yaw=map(math.radians,(-15.05,-65.22));f=np.array([math.cos(pitch)*math.cos(yaw),math.cos(pitch)*math.sin(yaw),math.sin(pitch)])
    right=np.array([-math.sin(yaw),math.cos(yaw),0]);up=np.cross(f,right);eye=np.array([89200.,2935000.,903.]);point=np.array([89200.,-128400.,903.]);focal=960/math.tan(math.radians(26))
    def project(p):
        d=p-eye;depth=d@f;return np.array([960+focal*(d@right)/depth,540-focal*(d@up)/depth])
    p0,p1=project(point),project(point+[0,0,1207.9]);delta=float(np.linalg.norm(p1-p0));assert delta<1 and max(abs(p0-[19,11]))<.5
    r=R(OUT/'author-rerun-route-check.json');assert all(r['verdict'].values())
    out=dict(passed=True,switchCheckConfigurations=24,farJumpConfigurations=24,maxProjectedPx=max(c['maxPx'] for c in a.values()),maxFarJumpSkylinePx=max(x['skylinePx'] for l in fj['lods'].values() for x in l['setups']),
        independentDamFoot=dict(pointB=q,groundM=ground,samples=samples,excessAboveGroundM=point_delta,candidateMaxDiffVsP0M=max(abs(v['zM']-samples['P0']['zM']) for v in samples.values()),classification='Inherited P0 shape, not new ramp-fade regression. Does not certify flat or walkable surface.'),
        independentLeftCornerCamera=dict(eyeUEcm=eye.tolist(),pitchYawRoll=[-15.05,-65.22,0],pixelPoint=p0.tolist(),pixelOther=p1.tolist(),deltaPx=delta,relationToMain280='Left corner. MAIN280 measured mirrored right corner, not this exact GPU camera.'),
        nonblockingNotes=[dict(id='E281-N01',file='README.md section2',observed='切回高档有1.1×滞后 reverses MAIN277 hysteresis direction.',expected='In the next integration metadata: downgrade beyond1.1T, upgrade belowT; keep old LOD between. No frozen-package edit or mesh re-export.'),
            dict(id='E281-N02',file='README.md section2',observed='不计遮挡，所以结果是上界 overstates finite raster/camera sampling.',expected='Call it the maximum of tested samples with conservative no-occlusion projection, not a global continuous bound; cite MAIN280 0.536px edge-envelope result.'),
            dict(id='E281-N03',file='Delivery count',observed='81 checksum entries plus SHA256SUMS itself = 82 files.',expected='Use explicit payload/total counts in next receipt; no repack required.')])
    W(OUT/'independent-review.json',out);print(json.dumps(out,ensure_ascii=False))

if __name__=='__main__':main()
