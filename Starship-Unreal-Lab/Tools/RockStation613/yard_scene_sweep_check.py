"""Conservative interval sweep against the MAIN702 author's static scene triangles."""
import json
import math
from pathlib import Path
import time

import numpy as np

from yard_stack_detail import current, digest, evidence, read, unpack

pivot=np.array([-32.,-71.])
rest=math.degrees(math.atan2(-40,42))
tip=np.array([10.,-111.])


def box(x,y,z0,z1):
    corners=np.array([[tip[0]+u,tip[1]+v,z] for u in (-x,x) for v in (-y,y) for z in (z0,z1)])
    sides=((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))
    return corners[[t for a,b,c,d in sides for t in ((a,b,c),(a,c,d))]]


class Scene:
    def __init__(self):
        scope=read(current/'scope.json')
        lod=scope['lods']['2']
        raw=unpack(Path(lod['file']))['tris'][:,:,[1,0,2]]/100+np.array(scope['row']['locationUeCm'])/100
        pieces=[raw[:444],raw[504:]]
        self.boom=raw[468:480]
        rock=evidence/'Foreground660/SM_MineRock_Foreground.fbx'
        pieces.append(unpack(rock)['tris'][:,:,[1,0,2]]/100)
        site=evidence/'Mouth620/bench/site.npz'
        with np.load(site) as store:
            pieces.extend(store[k] for k in store.files if k not in ('reuse02','foundation574/rock00'))
        tri=np.concatenate(pieces)
        low,high=tri.min(1),tri.max(1)
        near=(high[:,0]>=-112)&(low[:,0]<=48)&(high[:,1]>=-151)&(low[:,1]<=9)&(high[:,2]>=20)&(low[:,2]<=66)
        self.ids=np.flatnonzero(near)
        self.tri=tri[near]
        self.low,self.high=low[near],high[near]
        self.edge=np.roll(self.tri,-1,axis=1)-self.tri
        self.norm=np.cross(self.edge[:,0],self.edge[:,1])
        self.report=dict(sceneNPZ=digest(site),rockSHA=digest(rock),yardSHA=digest(Path(lod['file'])),
                         triangles=len(tri),broadPhaseRetained=len(self.tri))

    def prove(self,tri,ids,lo,hi,clear,part,depth=0):
        radius=np.linalg.norm(tri[:,:2]-pivot,axis=1).max()
        if part=='boom':
            if radius<3:return
            if radius<=8:
                ids=ids[(self.ids[ids]<72)|(self.ids[ids]>=84)]
        angle=math.radians((lo+hi)/2-rest)
        c,s=math.cos(angle),math.sin(angle)
        rotate=np.array([[c,s],[-s,c]])
        t=tri.copy()
        if part=='bin':
            t[:,:2]+=(tip-pivot)@rotate-(tip-pivot)
            radius=58.
        else:
            t[:,:2]=(tri[:,:2]-pivot)@rotate+pivot
        # Upper bound on displacement from the midpoint for every possible point.
        travel=radius*math.radians(hi-lo)/2
        margin=clear+travel+1e-8
        delta=np.maximum(np.maximum(self.low[ids]-t.max(0),t.min(0)-self.high[ids]),0.)
        ids=ids[(delta*delta).sum(1)<=margin**2]
        if not len(ids):return
        edges=np.roll(t,-1,axis=0)-t
        tn=np.cross(edges[0],edges[1])
        axes=np.concatenate((self.norm[ids,None,:],np.broadcast_to(tn,(len(ids),1,3)),
                            np.cross(self.edge[ids,:,None,:],edges).reshape(-1,9,3)),axis=1)
        left=t@axes.transpose(0,2,1)
        right=self.tri[ids]@axes.transpose(0,2,1)
        gap=np.maximum(left.min(1)-right.max(1),right.min(1)-left.max(1))
        separated=np.any(gap>margin*np.linalg.norm(axes,axis=2),axis=1)
        ids=ids[~separated]
        if not len(ids):return
        # Face normals suffice for overlap, but clearance can be along a
        # vertex-to-edge diagonal. Test those directions before further splitting.
        v=self.tri[ids]
        edge=self.edge[ids]
        diff=t[None,:,None,:]-v[:,None,:,:]
        projection=np.clip((diff*edge[:,None,:,:]).sum(-1)/np.maximum((edge*edge).sum(-1)[:,None,:],1e-20),0,1)
        axes=(diff-projection[:,:,:,None]*edge[:,None,:,:]).reshape(len(ids),9,3)
        left=t@axes.transpose(0,2,1)
        right=v@axes.transpose(0,2,1)
        gap=np.maximum(left.min(1)-right.max(1),right.min(1)-left.max(1))
        ids=ids[~np.any(gap>margin*np.linalg.norm(axes,axis=2),axis=1)]
        if not len(ids):return
        lengths=np.linalg.norm(edges,axis=1)
        i=int(np.argmax(lengths))
        if depth>28:
            raise ValueError((part,round(lo,4),round(hi,4),self.ids[ids][:6].tolist(),clear))
        if travel*2>lengths[i]:
            mid=(lo+hi)/2
            self.prove(tri,ids,lo,mid,clear,part,depth+1)
            self.prove(tri,ids,mid,hi,clear,part,depth+1)
        else:
            a,b,c=np.roll(tri,-i,axis=0)
            m=(a+b)/2
            for child in (np.array([a,m,c]),np.array([m,b,c])):
                self.prove(child,ids,lo,hi,clear,part,depth+1)

    def sweep(self,start,end,loaded,thresholds):
        top=46.82 if loaded else 37.95
        # Positive area surrogates enclose line ropes laterally as solid rectangles;
        # include the two end caps as well as the longitudinal faces.
        parts=dict(boom=self.boom,rope=box(.08,.08,top,47.32),hook=box(.7,.7,top-1.8,top))
        if loaded:parts.update(bin=box(1,1,42.02,44.02),sling=box(.01,.01,44.02,45.02))
        result={}
        startTime=time.monotonic()
        for name,tris in parts.items():
            clear=thresholds[name]
            # Every interval includes both endpoints, including the 180/-180 join.
            angles=np.linspace(start,end,math.ceil((end-start)/8)+1)
            try:
                for a,b in zip(angles[:-1],angles[1:]):
                    for tri in tris:self.prove(tri,np.arange(len(self.ids)),a,b,clear,name)
                result[name]=dict(certifiedLowerM=clear)
            except ValueError as e:
                result[name]=dict(unresolved=str(e))
            print(round(start,1),name,result[name],round(time.monotonic()-startTime,1),flush=True)
        return result


if __name__=='__main__':
    scene=Scene()
    # Lower clearances used to decide whether another object can limit either move.
    # Use the more detailed author's lower bounds for suspended loads when feasible.
    loaded=dict(boom=1.9617,rope=8.96,hook=7.16,bin=4.16,sling=6.16)
    parked=dict(boom=1.8279,rope=13.30,hook=11.24)
    report=dict(scene=scene.report,hoisted=scene.sweep(-150,-115.7,True,loaded),
                parked1=scene.sweep(rest,180,False,parked),parked2=scene.sweep(-180,-150,False,parked),
                limits='Static author scene and stock boom, no ship, no added MAIN701 truss. Surface separations on interval rotations. The r=3..8 m heel against the designated beam is handled separately.')
    (current/'erratum-scene-independent.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
