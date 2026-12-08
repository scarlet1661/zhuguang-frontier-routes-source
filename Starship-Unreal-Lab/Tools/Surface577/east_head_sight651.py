"""Identify intervening station geometry along the lines of sight that actually hit the head."""
import sys
import numpy as np
from east_head651 import out,pkg,family,read,write,ref


def main():
    sys.path.insert(0,str(family.parent/'ART-WORLD-14-belt-environment-v1/source-material-rebuild-p0'))
    import k6_fbxio as fbx
    source=next((pkg/'fbx').glob('*.fbx'))
    obj=next(x for x in fbx.read(str(source))['top'] if x.name=='Objects')
    geom=obj.one('Geometry')
    author=fbx.value(geom.one('Vertices').props[0]).reshape(-1,3)
    indices=fbx.value(geom.one('PolygonVertexIndex').props[0])
    faces=np.where(indices<0,-1-indices,indices).reshape(-1,3)
    # W04 native vertices (author X,-Y,Z) rendered with the fixed W04 basis.
    head=(author[:,[1,0,2]]/100 + [113,133,-2.05])[faces]
    scene=out.parent/'Tank647/geometry/scene.npz'
    with np.load(scene) as data:
        mask=np.char.startswith(data['b_inst'],'outer_hub/')
        tris=data['b_tris'][mask]/100
        names=data['b_inst'][mask]
    cam=read(out.parent/'Hub645/720/phase-108.json')['presentationMetrics']['samples'][-1]
    assert cam['file']=='berth-orbit-toward-hall.png'
    origin=np.asarray(cam['eyeInSiteCm'])/100
    forward,right,up=[np.asarray(cam[k]) for k in ('frontInSite','rightInSite','upInSite')]
    scale=640/np.tan(np.radians(cam['fov']/2))
    points=head.reshape(-1,3)-origin
    xy=np.stack((640+scale*(points@right)/(points@forward),360-scale*(points@up)/(points@forward)),axis=1)
    lo=np.floor(xy.min(0)).astype(int); hi=np.ceil(xy.max(0)).astype(int)
    def nearest(triangles):
        a,b,c=triangles.transpose(1,0,2)
        e1,e2=b-a,c-a
        q=np.cross(origin-a,e1)
        numerator=np.einsum('ij,ij->i',e2,q)
        def intersect(direction):
            p=np.cross(direction,e2)
            det=np.einsum('ij,ij->i',e1,p)
            det[np.abs(det)<1e-10]=np.nan
            u=np.einsum('ij,ij->i',origin-a,p)/det
            v=(q@direction)/det
            dist=numerator/det
            good=(u>=0)&(v>=0)&(u+v<=1)&(dist>0)
            hits=np.where(good,dist,np.inf); i=int(np.argmin(hits))
            return hits[i],i
        return intersect
    dock_hit=nearest(head); station_hit=nearest(tris)
    counts={}; valid=0
    for y in range(lo[1],hi[1]+1):
        for x in range(lo[0],hi[0]+1):
            direction=forward+(x+.5-640)/scale*right-(y+.5-360)/scale*up
            dock,_=dock_hit(direction)
            if not np.isfinite(dock):continue
            valid+=1;station,i=station_hit(direction)
            label=str(names[i]) if station<dock-.02 else 'visible'
            counts[label]=counts.get(label,0)+1
    write(out/'berth-rays.json',dict(camera=cam['file'],sourceGeometry=ref(scene),head=ref(source),
        projectedBounds720=[lo.tolist(),hi.tolist()],raysHittingHead=valid,nearestStationBeforeHead=counts,
        method='720p pixel-center two-sided geometric intersections. Labels identify station meshes, not shading or object recognition.'))
    print(lo,hi,valid,counts)


if __name__=='__main__':main()
