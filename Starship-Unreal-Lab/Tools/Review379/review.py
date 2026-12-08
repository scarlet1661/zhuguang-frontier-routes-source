"""Read-only proposal/SHA audit and independent analytic projection (no author code executed)."""
import hashlib,json,math
from pathlib import Path
import numpy as np
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent
PKG=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-OPT-02-model-detail-v1/proposal-p0'
OUT=LAB/'Automation/Evidence/Review379'
EXPECTED='aa4146f515f4e51abcf3dd23970d3347628877ee744a4a2714c8d1f057fe3a28'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_bytes())
def verify():
 assert sha(PKG/'SHA256SUMS.txt')==EXPECTED
 entries={n:h for h,n in (line.split('  ',1) for line in (PKG/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines())}
 actual={p.relative_to(PKG).as_posix() for p in PKG.rglob('*') if p.is_file()}
 assert actual==set(entries)|{'SHA256SUMS.txt'} and len(actual)==11
 assert all(sha(PKG/n)==h for n,h in entries.items())
 info=read(PKG/'data/strut.json');refs=[info['sources'][k] for k in ('fbx','manifest')]+list(info['sources']['frames'].values())
 assert all(sha(ROOT/r['path'])==r['sha256'] for r in refs)
 manifest=read(LAB/'SourceData/import-manifest.json');parts={p['id']:p for p in manifest['parts']}
 dump=read(PKG/'data/canopy-dump.json')
 vertices={k:np.asarray(v['verts'])*[100,-100,100] for k,v in dump.items()}
 for k,v in vertices.items():
  assert np.allclose(v.min(0),parts[k]['boundsMin'],atol=.05) and np.allclose(v.max(0),parts[k]['boundsMax'],atol=.05)
 native=[]
 for pid in ('part_01838','part_01839','part_01821','part_01822','part_01823','part_02243','part_02460','part_02461','part_02462','part_02463','part_02464','part_02465','part_02466'):
  p=parts[pid];asset=LAB/f"Content/Wayfarer/Meshes/{Path(p['fbx']).stem}_{pid}.uasset"
  native.append(dict(id=pid,path=str(asset),sha256=sha(asset),source=p))
 material=LAB/'Content/Wayfarer/Materials/Instances/MI_mat_0202.uasset'
 native.append(dict(id='MI_mat_0202',path=str(material),sha256=sha(material)))
 eye=np.array([725.,0.,187.]);V=vertices['part_01838'];F=dump['part_01838']['polys'];assert len(F)==106
 gv=vertices['part_01822'];gf=dump['part_01822']['polys'][0];gp=gv[gf[0]]
 gn=np.cross(gv[gf[1]]-gp,gv[gf[2]]-gp);gn/=np.linalg.norm(gn)
 if gn@(eye-gp)<0:gn=-gn
 # Convex projected hull, intersected analytically with perpendicular screen lines.
 def hull(points):
  pts=sorted(set(map(tuple,points)))
  def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
  low=[];high=[]
  for p in pts:
   while len(low)>1 and cross(low[-2],low[-1],p)<=0:low.pop()
   low.append(p)
  for p in reversed(pts):
   while len(high)>1 and cross(high[-2],high[-1],p)<=0:high.pop()
   high.append(p)
  return np.array(low[:-1]+high[:-1])
 def limits(poly,c,n):
  ts=[]
  for a,b in zip(poly,np.roll(poly,-1,axis=0)):
   mat=np.column_stack((n,-(b-a)))
   if abs(np.linalg.det(mat))<1e-10:continue
   t,u=np.linalg.solve(mat,a-c)
   if -1e-8<=u<=1+1e-8:ts.append(float(t))
  return (min(ts),max(ts)) if len(ts)>1 else (0.,0.)
 geom={};projections=[]
 for side,ids in (('left',[70,71]),('right',[68,69])):
  pts=np.unique(np.concatenate([V[F[i]] for i in ids]).round(5),axis=0);assert len(pts)==4
  top=pts[pts[:,2]>200].mean(0);bottom=pts[pts[:,2]<200].mean(0)
  lateral=pts[pts[:,2]>200][1]-pts[pts[:,2]>200][0];width=float(np.linalg.norm(lateral));lateral/=width
  axis=bottom-top;length=float(np.linalg.norm(axis));axis/=length
  normal=np.cross(axis,lateral);normal/=np.linalg.norm(normal)
  if normal@(eye-pts.mean(0))<0:normal=-normal
  thickness=float(np.ptp(pts@normal));gap=(pts-gp)@gn
  assert abs(width-4.5)<.001 and abs(length-148)<.1 and thickness<.001 and np.max(np.abs(gap-.4))<.001
  geom[side]=dict(faces=ids,verticesUECm=pts.tolist(),widthCm=width,lengthCm=length,thicknessCm=thickness,gapToGlassCm=gap.tolist(),normal=normal.tolist())
  for height in (720,1080):
   w=height*16/9;f=(w/2)/math.tan(math.radians(38))
   def project(p):
    d=np.asarray(p)-eye;return np.stack((w/2+d[...,1]/d[...,0]*f,height/2-d[...,2]/d[...,0]*f),axis=-1)
   def prism(section):return hull(project([m+lateral*u+normal*v for m in (top,bottom) for u,v in section]))
   current=prism([(-2.25,0),(2.25,0)]);candidate=prism([(-1.85,0),(1.85,0),(1.85,.5),(1.35,1),(-1.35,1),(-1.85,.5)])
   a,b=project(top),project(bottom);v=b-a;u=v/np.linalg.norm(v);n=np.array([-u[1],u[0]])
   # Match author's above-visor portion, clipping centreline to screen; finite 1001 samples, not continuous proof.
   t0=0.;t1=min(1.,(705*height/1080-a[1])/v[1])
   for j,bound in ((0,w),(1,height)):
    if abs(v[j])>1e-9:
     l,r=sorted(((0-a[j])/v[j],(bound-a[j])/v[j]));t0=max(t0,l);t1=min(t1,r)
   checks=[]
   for q in np.linspace(0,1,1001):
    c=a+v*(t0+(t1-t0)*q);old=limits(current,c,n);new=limits(candidate,c,n)
    checks.append(dict(fraction=float(q),baselinePx=old[1]-old[0],candidatePx=new[1]-new[0],growthPx=(new[1]-new[0])-(old[1]-old[0]),edgeOutsidePx=max(old[0]-new[0],new[1]-old[1],0)))
   maxgrowth=max(x['growthPx'] for x in checks)
   # Geometry width is the proposal gate; actual lit silhouette and full turn-head remain candidate acceptance.
   assert maxgrowth<0,(side,height,maxgrowth)
   projections.append(dict(side=side,height=height,samples=1001,maxWidthGrowthPx=maxgrowth,maxEdgeOutsideBaselinePx=max(x['edgeOutsidePx'] for x in checks),quartiles=[checks[i] for i in (250,500,750)]))
 out=dict(passed=True,package=str(PKG),manifestSha256=EXPECTED,files=len(actual),contentHashes=entries,sources=refs,nativeAssets=native,
  geometry=geom,geometryBasis='independent calculations from hash-locked author dump; native single-component check separate',projection=projections,
  interpretation='1001 finite geometric samples per strut/resolution; not native rendered width acceptance or continuous proof',expectedCandidateTriangles=142,
  installed=False,authorPackageUnchanged=True)
 OUT.mkdir(parents=True,exist_ok=True);(OUT/'resource-review.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
 return dict(passed=True,files=len(actual),sources=len(refs),projection=projections)
if __name__=='__main__':print(json.dumps(verify(),ensure_ascii=False))
