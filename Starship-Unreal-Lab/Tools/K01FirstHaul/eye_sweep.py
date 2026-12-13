"""Measure camera travel against the R34 export that was used for the Native cockpit.
No R34 files are modified. No rear uses of the seat, body IK or implied standing pose.
"""
from isolate import OUT,digest,load,store
import numpy as np
import struct,sys,math,json
ROOT=OUT.with_name('K01HelmIntegration')/'native-r34'
GLB=ROOT/'K01-helm.glb'

def model():
    p=GLB.read_bytes()
    magic,version,length,n,chunk=struct.unpack_from('<5I',p)
    assert (magic,version,length,chunk)==(0x46546c67,2,len(p),0x4e4f534a)
    g=json.loads(p[20:20+n])
    assert len(g['buffers'])==1 and all('mesh' in i and len(i.keys()-{'name','mesh'})==0 for i in g['nodes'])
    def get(a):
        i=g['accessors'][a]
        v=g['bufferViews'][i['bufferView']]
        assert 'byteStride' not in v and v['buffer']==0
        size={'SCALAR':1,'VEC3':3}[i['type']]
        ofs=v.get('byteOffset',0)+i.get('byteOffset',0)+n+28
        return np.frombuffer(p,{5125:'<u4',5126:'<f4'}[i['componentType']],size*i['count'],ofs).reshape(-1,3)
    native=load(ROOT/'native-reopened.json')
    intake=load(ROOT/'prepared.json')
    assert digest(GLB)==intake['geometry'] and digest(ROOT/'runtime.json')==intake['runtimeSHA256']
    export=load(ROOT/'runtime.json')['modules']
    removed=load(ROOT/'degenerate-source.json')
    assert native['passed'] and len(g['nodes'])==len(native['modules'])
    for node in g['nodes']:
        name=node['name']
        record,=[r for r in native['modules'] if r['asset'].split('.')[-1]==name]
        parts=[]
        for piece in g['meshes'][node['mesh']]['primitives']:
            xyz=get(piece['attributes']['POSITION'])[:,[0,2,1]]*100.  # Native UE bounds establish X,Z,Y (positive Y on the control stick)
            parts.append(xyz[get(piece['indices'])])
        a=np.concatenate(parts)
        original,=[e for e in export if e['asset']==record['asset']]
        # Unreal strips degenerates. Test against every triangle exported,
        # require exact count versus GLB and bound all removals by intake audit.
        assert len(a)==original['triangles']
        assert 0<=len(a)-record['triangles']<=removed.get(name,0),name
        assert np.max(abs(np.array([a.min((0,1)),a.max((0,1))])-record['boundsUE']))<.25,name
        yield name,a

def dot(a,b):return np.einsum('ij,ij->i',a,b)
def distance(q,faces):
    a,b,c=faces.transpose(1,0,2)
    n=np.cross(b-a,c-a)
    nn=dot(n,n)
    inside=nn>1e-14
    d=dot(n,q-a)**2/np.maximum(nn,1e-14)
    line=np.full(len(a),np.inf)
    for x,y in ((a,b),(b,c),(c,a)):
        e=y-x;r=q-x
        inside &= dot(n,np.cross(e,r))>=0
        t=np.clip(dot(r,e)/np.maximum(dot(e,e),1e-14),0,1)
        closest=r-e*t[:,None]
        line=np.minimum(line,dot(closest,closest))
    return np.sqrt(np.where(inside,d,line))

def player_path(d):
    moves=[s for s in load(d/'events.json') if s.get('op')=='key' and s.get('value')=='E']
    samples=load(d/'samples.json')
    paths=[]
    for i,first in enumerate(moves):
        a=first['time']
        stop=moves[i+1]['time']-.05 if i+1<len(moves) else a+4.
        track=[s for s in samples if 'scene' in s and a-.13<=s['time']<=min(a+4.,stop)]
        if not track:continue
        p=track[0]['time']
        t=0.;line=[]
        for s in track:
            if not s['paused']:t+=s['time']-p
            p=s['time']
            if t>1.53:break
            line.append(s['scene']['eye'])
        line=np.array(line)
        if len(line)<2:continue
        # Only helm entries and exits. The observer samples at a lower rate than the render
        # thread, so include all intermediate samples on each chord.
        if min(np.linalg.norm(line-[725.,0.,187.],axis=1))>.3:continue
        keep=np.r_[True,np.linalg.norm(np.diff(line,axis=0),axis=1)>.001]
        line=line[keep]
        if len(line)>1:paths.append(line)
    return paths

def sweep(name):
    home=OUT/'tests'/name
    paths=player_path(home)
    assert len(paths)>=1
    if name.startswith('swing'):assert len(paths)==9,len(paths)
    knots=np.concatenate(paths)
    regionLow=knots.min(0)-25.
    regionHigh=knots.max(0)+25.
    nodes=[];ids=[];table=[]
    for k,(tag,tri) in enumerate(model()):
        select=(tri.max(axis=1)>=regionLow).all(1)&(tri.min(axis=1)<=regionHigh).all(1)
        nodes.append(tag)
        table.append(tri[select]);ids.extend([k]*np.count_nonzero(select))
    ids=np.array(ids);table=np.concatenate(table)
    lo=table.min(axis=1);hi=table.max(axis=1)
    results=[]
    for path in paths:
        # min Euclidean distance to any fixed triangle is 1-Lipschitz.
        # Endpoints plus samples spaced by <=1 cm bound the entire polyline.
        points=np.concatenate([np.linspace(x,y,max(2,math.ceil(np.linalg.norm(x-y))+1)) for x,y in zip(path,path[1:])])
        bound=25.;key=None
        for batch in np.array_split(points,max(1,len(points)//12)):
          near=np.flatnonzero(np.all((lo<=batch.max(0)+bound)&(hi>=batch.min(0)-bound),axis=1))
          if not len(near):continue
          low=lo[near];high=hi[near]
          for q in batch:
            use=near[np.all((low<=q+bound)&(high>=q-bound),axis=1)]
            if not len(use):continue
            d=distance(q,table[use])
            j=d.argmin()
            if d[j]<bound:
                bound=float(d[j]);key=(nodes[ids[use[j]]],q.tolist())
        result=dict(samples=len(path),arc=path.tolist(),conservativeCm=bound-.5,nearest=key)
        print(len(path),round(bound-.5,2),str(key)[:71])
        results.append(result)
    ok=all(m['conservativeCm']>=10 and m['samples']>=4 for m in results)
    store(home/'eye-sweep.json',dict(source=digest(GLB),matchesR34=len(nodes),runs=results,clears10cm=ok,
        limit='Swept on chords of sampled optical centres, R34 GLB, no body mesh or hands.'))
    if not ok:raise RuntimeError("insufficient near-plane margin or missing transition samples")
if __name__=='__main__':sweep(sys.argv[1])
