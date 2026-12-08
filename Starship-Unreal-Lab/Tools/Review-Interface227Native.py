"""Compare source FBX and actual UE render-buffer topology (incl. flat glyph boundaries)."""
from pathlib import Path
import sys,json,hashlib,collections,numpy as np
L=Path(__file__).resolve().parents[1];O=L/'Automation/Evidence/Interface227-20261029';A=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-01-interface-rebuild-v1/staging-b3'
sys.dont_write_bytecode=True;sys.path.insert(0,str(A/'source'));from coplanar_raw import parse_fbx,find
read=lambda p:json.loads(p.read_text('utf-8-sig'));run=read(O/'native-run.json');ev=Path(run['evidence']);assert read(ev/'status.json')['passed']
def topo(tris):
 e=collections.Counter()
 for t in tris:
  for a,b in zip(t,np.roll(t,-1)):e[tuple(sorted((int(a),int(b))))]+=1
 return e
rows=[]
for name in read(A/'manifest.json')['delivered']:
 g=find(find(parse_fbx(str(A/'fbx'/(name+'.fbx'))),'Objects')[0][2],'Geometry')[0]
 v=np.asarray(find(g[2],'Vertices')[0][1][0]).reshape(-1,3)*[100,-100,100]
 unique,inv=np.unique(np.round(v,6),axis=0,return_inverse=True);tris=[];poly=[]
 for k in find(g[2],'PolygonVertexIndex')[0][1][0]:
  poly.append(k if k>=0 else -k-1)
  if k<0:
   tris.extend([[inv[poly[0]],inv[poly[j]],inv[poly[j+1]]] for j in range(1,len(poly)-1)]);poly=[]
 src=collections.Counter(tuple(sorted(t)) for t in tris);edges=topo(tris)
 r=read(ev/('reload-'+name+'-render.json'));uv=np.asarray(r['verticesCm']);mapping=[];maxerr=0
 for start in range(0,len(uv),128):
  ds=np.sum((uv[start:start+128,None,:]-unique[None,:,:])**2,axis=2);idx=np.argmin(ds,axis=1);mapping.extend(idx);maxerr=max(maxerr,float(np.sqrt(ds[np.arange(len(idx)),idx]).max()))
 native=np.asarray(mapping)[np.asarray(r['triangles']).reshape(-1,3)];actual=collections.Counter(tuple(sorted(t)) for t in native);ne=topo(native)
 row=dict(name=name,passed=src==actual and edges==ne and maxerr<.001,sourceTriangles=len(tris),nativeTriangles=len(native),maxVertexErrorCm=maxerr,sourceBoundaryEdges=sum(n==1 for n in edges.values()),nativeBoundaryEdges=sum(n==1 for n in ne.values()),missingTriangles=sum((src-actual).values()),addedTriangles=sum((actual-src).values()),newBoundaryEdges=sum(n==1 and edges.get(e)!=1 for e,n in ne.items()))
 rows.append(row)
out=dict(task='MAIN227',passed=all(r['passed'] for r in rows),rows=rows,nativeRun=str(ev),note='Planar ink has intentional contour boundaries. Exact welded triangles and edge incidence must be preserved; do not require all glyphs to be closed solids.',gpuVerified=False,installed=False)
(O/'native-review.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf-8');print(json.dumps(dict(passed=out['passed'],rows=len(rows),failures=[r for r in rows if not r['passed']])));assert out['passed']
