"""Cut local clearance under the launch turn using the delivered cavern's existing floor vertices."""
import sys
from pathlib import Path
import numpy as np
from candidate_review import out, game, observe_stop_request
from site_checks import hits

sys.path.insert(0,str(game.lab/'Tools/Outer561'))
from review import unpack, k

folder=out/'launch-channel'

def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)

def prepare():
    folder.mkdir(exist_ok=True)
    original=Path(game.read(out/'admission.json')['fbx'])
    model=unpack(original)
    v=model['vertices'].copy()
    # Source axes expressed in metres at the station. Lower the floor between the
    # end of the berth and the natural falloff outside the mouth, keeping both banks.
    y,x,z=v.T/100
    depth=15.5*smooth(84,151,x)*(1-smooth(249,290,x))*(1-smooth(19,38,abs(y)))
    depth*=smooth(-34,-22,z)*(1-smooth(-4.8,-3,z))
    moved=depth>1e-8
    assert moved.any() and (x[moved]>84).all() and (abs(y[moved])<38).all()
    v[:,2]-=100*depth
    old=model['tris']
    new=v[model['indices']]
    changed=moved[model['indices']].any(axis=1)
    def face_basis(t):
        a=t[:,1]-t[:,0]
        a/=np.linalg.norm(a,axis=1)[:,None]
        b=np.cross(a,t[:,2]-t[:,0])
        b/=np.linalg.norm(b,axis=1)[:,None]
        return np.stack([a,np.cross(b,a),b],axis=1)
    basis0,basis1=face_basis(old[changed]),face_basis(new[changed])
    assert np.min((basis0[:,2]*basis1[:,2]).sum(1))>.5
    rotation=basis0.transpose(0,2,1)@basis1
    doc=k.read(original)
    g=next(o for o in doc['top'] if o.name=='Objects').one('Geometry')
    def replace(node,data):
        node.props[0]=k.array(chr(node.props[0][0]),data)
    replace(g.one('Vertices'),v)
    for layer,prop in [('Normal','Normals'),('Tangent','Tangents'),('Binormal','Binormals')]:
        n=g.one('LayerElement'+layer)
        src=n.one(prop)
        data=k.value(src.props[0]).reshape(-1,3)
        if n.find(prop+'Index'):
            idx=n.one(prop+'Index')
            raw=k.value(idx.props[0]).reshape(-1,3)
            rotated=data[raw[changed]]@rotation
            raw[changed]=np.arange(rotated.size//3).reshape(-1,3)+len(data)
            replace(idx,raw)
            replace(src,np.concatenate((data,rotated.reshape(-1,3))))
        else:
            data=data.reshape(-1,3,3)
            data[changed]=data[changed]@rotation
            replace(src,data)
    result=folder/original.name
    result.write_bytes(k.write_bytes(doc))
    saved=unpack(result)
    assert np.array_equal(saved['tris'][~changed],old[~changed]) and np.array_equal(saved['uv'],model['uv'])
    assert np.array_equal(saved['slots'],model['slots'])
    assert np.array_equal(v.min(0),model['vertices'].min(0)) and np.array_equal(v.max(0),model['vertices'].max(0))
    before,after=[a[:,:,[1,0,2]]/100 for a in (old,new)]
    floors={}
    for x0 in (80,100,135.6,155,200,250,299):
        p=np.array([x0,.123,0]);d=np.array([0.,0.,-1.])
        floors[str(x0)]=[-float(hits(a,p,d).min()) for a in (before,after)]
    assert floors['135.6'][1]<-15 and floors['200'][1]<-20
    game.write(folder/'change.json',dict(originalSHA=game.digest(original),localFBX=game.digest(result),
        changedVertices=int(moved.sum()),changedTriangles=int(changed.sum()),totalTriangles=len(old),
        cutDepthMaxM=float(depth.max()),centreFloorZM=floors))

def pack():
    info=game.read(folder/'launch-reopen.json')
    table=game.read(out/'rock-joint/bundle/assembly.json')
    root=next(r for r in table['pieces'] if r['id']=='belt_mine/foundation574/rock00')
    root['asset']=info['asset']
    game.write(folder/'asset.json',info)
    cuts=game.read(out/'rock-joint/check-join.json')
    game.bundle(folder,Path(info['asset'][6:]),'RockStation613LaunchCook',assembly=table,
                extra_assets=[v['asset'] for v in cuts.values()])

def fly(h):
    record=game.read(folder/'build/build.json')
    binary=folder/'build'/game.exe.name
    assert record['sha']==game.digest(binary) and record['hostRestored']
    game.capture('Cavern613',binary=binary,folder=folder/str(h),bundle_dir=folder/'bundle',height=h)

if __name__=='__main__':
    observe_stop_request()
    {'prepare':prepare,'pack':pack,'720':lambda:fly(720),'1080':lambda:fly(1080)}[sys.argv[1]]()
