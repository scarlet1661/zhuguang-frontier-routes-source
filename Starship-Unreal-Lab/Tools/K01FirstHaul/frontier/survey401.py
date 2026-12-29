"""Generate the K01 reverse gauge calibration from the 5.9 source mesh.
Run inside the project. Coordinates are metres from the flight datum.
No triangles, material data or user paths are saved in the gauge.
"""
from pathlib import Path
import sys,json,hashlib
lab=Path(__file__).resolve().parents[3]
ev=lab/'Automation/Evidence/K01FirstHaul'
def rd(p):return json.loads(p.read_bytes())
import base64,struct,numpy as np
site=lab/'Builds/美术台';idx=rd(ev/'ue59/skin-source.json');c=idx['parts']
src=site/('kes-tern-'+c['web'][:14]+'.js')
body=src.read_text('utf-8-sig').strip()
assert body.startswith('window.putAsset(') and body.endswith(');')
ref=json.loads('['+body[len('window.putAsset('):-2]+']')
import zlib
data=zlib.decompress(base64.b64decode(ref[-1],validate=True))
assert data[:4]==b'glTF' and hashlib.sha256(data).hexdigest()==c['web']
size=struct.unpack('<I',data[12:16])[0];g=json.loads(data[20:20+size]);buf=memoryview(data)[size+28:];nodes=g['nodes']

def positions(node):
 mesh=g['meshes'][node['mesh']];vv=[]
 for prim in mesh['primitives']:
  t=g['accessors'][prim['attributes']['POSITION']];view=g['bufferViews'][t['bufferView']]
  assert t['type']=='VEC3' and t['componentType']==5126 and not view.get('byteStride') and not node.keys()&{'matrix','rotation','scale'}
  pos=np.frombuffer(buf,'<f4',count=t['count']*3,offset=t.get('byteOffset',0)+view.get('byteOffset',0)).reshape(-1,3).astype('float64')
  vv.append((pos+node.get('translation',[0,0,0]))[:,[2,0,1]]*[-1.,1.,1.])
 return np.vstack(vv)
by={n['name']:positions(n)for n in nodes if 'mesh'in n}

assert nodes[0]['children']==list(range(1,len(nodes))) and len(by)==len(nodes)-1
native=rd(ev/'ue59/imports/972.json')
assert native['engine']['MinorVersion']==9 and native['engine']['MajorVersion']==5
# Use the sealed survey directly. Check that the pressure and shoulder pieces
# share the physical import origins, not the pivots of an older GLB.
for k,name in [('part_02484','Pressure'),('part_02487','Port'),('part_02488','Starboard'),('SM_K01_ForwardShell829','Crown')]:
 part=idx['assets']['SM_Kestrel'+name]
 vs=by[k]
 assert np.max(abs((np.array([vs.min(0),vs.max(0)])*100-np.array(part['pivotCm']))-np.array(part['bounds'])))<.04
# The jamb inner faces and the near edge of all four floor lines.
world=rd(lab/'SourceData/RuntimeWorld/import-manifest.json')
anchors={}
for loc in ['haven','relay','meadow']:
 pp=[p for p in world['parts']if p['sourceId'].startswith('world/'+loc+'/FreightHangar/')]
 floor,=[q for q in pp if q['name']=='HangarFloor']
 def box(p):
  return (np.asarray([p['boundsMin'],p['boundsMax']])[:,:2]-np.array(floor['origin'])[:2])*.01
 anchors[loc]=[]
 for x0,y0,x1,y1 in [(-13.5,-8.54,13.5,-8.46),(-13.5,8.46,13.5,8.54),
                       (-13.54,-8.5,-13.46,8.5),(13.46,-8.5,13.54,8.5),
                       (47.3,-24.,48.7,-14.),(47.3,14.,48.7,24.)]:
  match,=[q for q in pp if np.max(abs(box(q).ravel()-[x0,y0,x1,y1]))<.003]
  anchors[loc].append(match['id'])
P=np.concatenate(list(by.values()),axis=0)
assert np.isfinite(P).all() and -12.45<P[:,0].min()<-12.4 and np.max(abs(P[:,1]))<6.7

def samples(p):
 # Incremental 3-D support polytope. Each omitted survey vertex is on or
 # behind the supporting planes within 1 cm. Keep the true cardinal limits.
 def extreme(d):
  return int(np.argmax(p[:,0]*d[0]+p[:,1]*d[1]+p[:,2]*d[2]))
 a,b=extreme((1,0,0)),extreme((-1,0,0))
 c=extreme((0,1,0))
 u=np.cross(p[a]-p[b],p[c]-p[b])
 d=extreme(u)
 if abs((p[d]-p[b])@u)<abs((p[extreme(-u)]-p[b])@u):d=extreme(-u)
 mid=p[[a,b,c,d]].mean(axis=0)
 faces={}
 def add(i,j,k,cloud):
  n=np.cross(p[j]-p[i],p[k]-p[i]);mag=np.linalg.norm(n)
  assert mag>1.e-9
  n=n/mag
  if n@(mid-p[i])>0:
   n*=-1;j,k=k,j
  h=n@p[i];w=p[cloud]
  diff=w[:,0]*n[0]+w[:,1]*n[1]+w[:,2]*n[2]-h
  cut=cloud[diff>1.e-8]
  faces[(i,j,k)]=(n,h,cut,int(cloud[np.argmax(diff)]) if len(cut) and float(diff.max())>.006 else -1)
 ids=np.arange(len(p))
 for tri in [(a,b,c),(a,b,d),(b,c,d),(a,c,d)]:add(*tri,ids)
 for _ in range(1500):
  v=next((r[3]for r in faces.values()if r[3]>=0),-1)
  if v<0:break
  lit=[f for f,(n,h,_,_)in faces.items() if n@p[v]>h+1.e-9]
  edges=set();unseen=[]
  for f in lit:
   unseen.append(faces.pop(f)[2])
   for i,j in zip(f,f[1:]+f[:1]):
    if (j,i)in edges:edges.remove((j,i))
    else:edges.add((i,j))
  cloud=np.unique(np.concatenate(unseen))
  for i,j in sorted(edges):add(i,j,v,cloud)
 else:raise ValueError('non-convergent hull')
 chosen={i for f in faces for i in f}
 for k in range(3):
  chosen.add(int(np.argmax(p[:,k])));chosen.add(int(np.argmin(p[:,k])))
 return p[sorted(chosen)]

def source():
 v=samples(P)
 s='// 5.9 K01 fitted hull support, metres, +X bow +Y starboard +Z up.\n// Survey '+c['web']+'\n'
 return s+'static constexpr Tip Profile[] = {\n'+''.join('    {%.5f,%.5f,%.5f},\n'%tuple(x)for x in v)+'};\n'
if __name__=='__main__':
 s=source()
 print(len(P),len(s.splitlines())-4,anchors)
 if '--check' in sys.argv:assert Path(__file__).with_name('support401.inl').read_text('utf8')==s
 else:print(s,end='')
