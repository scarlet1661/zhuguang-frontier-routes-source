"""MAIN184 CPU checks of preview metadata, sample coverage and mip gradients."""
from pathlib import Path
import importlib.util,json,os,sys
sys.dont_write_bytecode=True
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
import numpy as np
LAB=Path(__file__).resolve().parents[1];E=LAB/'Automation/Evidence/QingheR5-20261026'
ROOT=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-006D-qinghe-terrain-material/staging-r5'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
spec=importlib.util.spec_from_file_location('ref',ROOT/'source/scripts/field_r5_reference.py');ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
lut=ref.load_luts(ROOT/'textures/T_QH_ParcelBands_LUT.png',ROOT/'textures/T_QH_ParcelRandom_LUT.png')
views=read(ROOT/'data/render-params.json')['views'];groups={}
for v in views:
    name=v['file'].rsplit('_',1)[0];groups.setdefault(name,[]).append({k:x for k,x in v.items() if k!='file'})
same=all(len(g)==3 and g[0]==g[1]==g[2] for g in groups.values())
old=read(LAB/'Automation/Evidence/QingheMaterial-20261026/20261026-203535-b75b0138/material-plan.json')
coverage=[]
for t in old['targets']:
    s=np.array(t['vertexSamples']);world=(s[:,:3]+np.array(t['pivotUeCm']))/100;xy=world[:,[1,0]];mask=s[:,4]>0;xy=xy[mask];r=np.linalg.norm(xy,axis=1)
    angle=np.degrees(np.arctan2(xy[:,1],xy[:,0]))%360;seam=np.abs((angle-330+180)%360-180)
    coverage.append(dict(name=t['name'],fieldVertices=int(mask.sum()),maxFieldRadiusM=float(r.max(initial=0)),nearestBranchAngleDeg=float(seam.min(initial=180))))
rng=np.random.default_rng(184);p=rng.uniform([-750,-750],[750,750],(10000,2));a=ref.contour(p[:,0],p[:,1],lut);keep=(a['edgeM']>.05)&(a['r']>100);p=p[keep];a=ref.contour(p[:,0],p[:,1],lut)
eps=1e-4;worst=0.
for axis in range(2):
    d=np.zeros_like(p);d[:,axis]=eps;b=ref.contour(*(p+d).T,lut);c=ref.contour(*(p-d).T,lut)
    numerical=np.stack(((b['u']-c['u'])/(2*eps*8),-(b['v']-c['v'])/(2*eps*8)),axis=1)
    rho=a['rho'];r=a['r'];ca=np.cos(a['alphaRad']);sa=np.sin(a['alphaRad']);da=rho*(-p[:,1] if axis==0 else p[:,0])/(r*r);dr=p[:,axis]/r
    analytic=np.stack(((ca*da-sa*dr)/8,(sa*da+ca*dr)/8),axis=1);worst=max(worst,float(np.abs(numerical-analytic).max()))
checks=[dict(name='24 source previews same camera/exposure/light in eight groups',passed=same),dict(name='all G-positive sample vertices inside LUT and away from atan2 branch',passed=all(v['maxFieldRadiusM']<2048 and v['nearestBranchAngleDeg']>1 for v in coverage)),dict(name='continuous-frame derivatives match finite differences away from parcel edges',passed=worst<1e-6)]
r=dict(task='MAIN184',checks=checks,passed=all(c['passed'] for c in checks),coverage=coverage,derivativeSamples=len(p)*2,maxDerivativeError=worst,gpuVerified=False,sourceWritten=False)
(E/'projection-review.json').write_text(json.dumps(r,indent=2),encoding='utf-8');print(json.dumps(r))
