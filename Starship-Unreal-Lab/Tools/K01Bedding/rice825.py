"""Round the ends of the already settled 824 kernels without re-packing the serving."""
from math import copysign, cos, pi, sin, sqrt, tau
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import rice824


LOWER = (-.974, -.70, .70, .974)
UPPER = (-.978, -.78, 0., .78, .978)


def transverse(u,power):
    return sqrt(max(0.,1.-abs(u)**power))


def profile_width(stations,radii,u):
    us=(-1.,*stations,1.)
    rs=(0.,*radii,0.)
    for left,right,r0,r1 in zip(us,us[1:],rs,rs[1:]):
        if u<=right:
            return r0+(r1-r0)*(u-left)/(right-left)
    return 0.


def add_kernel(part,old,grain,lower,normals):
    # A cooked kernel has full shoulders and short rounded ends. The final fan
    # spans only 1.1–1.3 percent of its length. The 824 fan spanned 15–22 percent.
    stations=LOWER if lower else UPPER
    sides=6 if lower else 8
    power=7.4+grain.bias*6.
    rings=[]
    def point(u,v,h,n):
        x,y=grain.xy(u,v)
        z=grain.z+grain.tx*(x-grain.x)+grain.ty*(y-grain.y)+h*grain.height
        # Dual basis of the original (pitched, sheared) resting frame. Blender
        # X and Y both point opposite the bowl's local X and Y directions.
        a,b,c=n
        nx=-(a*grain.c-b*grain.s-grain.tx*c)
        ny=-(a*grain.s+b*grain.c-grain.ty*c)
        scale=1/sqrt(nx*nx+ny*ny+c*c)
        normals.append((nx*scale,ny*scale,c*scale))
        return part.point(x,y,max(z,old.floor_z(x,y)+.016))
    ends=(point(-1.,0.,-.05,(-1,0,0)),point(1.,0.,.025,(1,0,0)))
    for u in stations:
        r=transverse(u,power)
        dr=-copysign(.5*power*abs(u)**(power-1)/r,u)
        ring=[]
        for k in range(sides):
            a=tau*k/sides
            ca,sa=cos(a),sin(a)
            asym=1.+grain.bias*u
            v=r*ca*asym+grain.bend*(1-u*u)
            h=r*sa
            # Analytic normal to the soft surface. Even hidden lower grains use
            # continuous normals, so an exposed shoulder never inherits a crease.
            du_v=grain.width*((dr*asym+r*grain.bias)*ca-2*grain.bend*u)
            du_h=grain.height*dr*sa
            da_v=-grain.width*r*sa*asym
            da_h=grain.height*r*ca
            normal=(da_v*du_h-da_h*du_v,da_h*grain.length,-da_v*grain.length)
            ring.append(point(u,v,h,normal))
        rings.append(ring)
    for k in range(sides):
        j=(k+1)%sides
        v0,v1=k/sides,(k+1)/sides
        for i,(a,b) in enumerate(zip(rings,rings[1:])):
            u0,u1=(1+stations[i])/2,(1+stations[i+1])/2
            part.face((a[k],a[j],b[j],b[k]),"RiceGrain",[(u0,v0),(u0,v1),(u1,v1),(u1,v0)])
        for cap,ring,u,edge in ((ends[0],rings[0],(stations[0]+1)/2,0.),(ends[1],rings[-1],(stations[-1]+1)/2,1.)):
            part.face((cap,ring[k],ring[j]),"RiceGrain",[(edge,.5),(u,v0),(u,v1)])
    return profile_width(stations,[transverse(u,power) for u in stations],.90)


def build(legacy):
    # Use the exact 824 sampling and settling once. Rounding is a surface-only
    # operation on the resulting kernels and never changes a neighbour's pose.
    heap=rice824.Heap(legacy)
    packing=rice824.Packing(heap)
    targets=packing.targets()
    lower,lo=packing.layer(targets,True)
    upper,hi=packing.layer(targets,False)
    normals=[]
    class SmoothKernels(legacy.Food):
        def emit(self,uvnames):
            obj=super().emit(uvnames)
            mesh=obj.data
            mesh.set_sharp_from_angle(angle=pi)
            mesh.normals_split_custom_set_from_vertices(normals)
            mesh.update()
            assert len(mesh.vertices)==len(normals) and mesh.has_custom_normals
            return obj
    bed=heap.mesh()
    grains=SmoothKernels("Rice-grains")
    widths={}
    for buried,layer in ((True,lower),(False,upper)):
        values=sorted(add_kernel(grains,legacy,g,buried,normals) for g in layer)
        older=(-.58,.56) if buried else (-.70,-.02,.65)
        widths["lower" if buried else "upper"]=dict(
            baselineWidthFractionAt90PercentHalfLength=round(profile_width(older,[sqrt(1-u*u) for u in older],.90),4),
            roundedWidthFractionAt90PercentHalfLengthMedian=round(values[len(values)//2],4))
    def sizes(attr):
        samples=sorted(20*getattr(g,attr) for g in packing.all)
        return [round(samples[int((len(samples)-1)*p)],2) for p in (.05,.50,.95)]
    stats=dict(individualGrains=lo+hi,lowerGrains=lo,upperGrains=hi,
               kernelLengthMmP05MedianP95=sizes("length"),kernelWidthMmP05MedianP95=sizes("width"),
               occupiedPlanAreaFraction=round(sum(p in packing.cover for p in targets)/len(targets),4),
               projectedSamplingStepMm=rice824.CELL*10,riceTriangles=sum(grains.cells.values()),
               recessedCoreTriangles=sum(bed.cells.values()),endProfiles=widths,
               tipFanLengthFractionPerEnd={"lower":.013,"upper":.011},analyticSmoothNormals=True)
    return bed,grains,stats


def inspect_files():
    """Independently inspect the stored meshes, including every individual kernel pose."""
    import json
    import bpy
    import numpy as np
    root=Path(__file__).resolve().parents[2]/"Automation/Evidence"
    anchors=[]
    measurements={}
    for version,layout in (("824",((2161,5,2),(1564,6,3))),
                           ("825",((2161,6,4),(1564,8,5)))):
        path=root/("K01Breakfast"+version)/"model"
        meta=json.loads((path/"geometry.json").read_bytes())
        scene=path/meta["editableScene"]
        bpy.ops.wm.open_mainfile(filepath=str(scene))
        obj=bpy.data.objects["Breakfast-Rice-grains"]
        mesh=obj.data
        positions=np.empty(len(mesh.vertices)*3,dtype=np.float32)
        mesh.vertices.foreach_get("co",positions)
        positions=positions.reshape((-1,3)).astype(float)
        offset=0
        placed=[]
        results={}
        for label,(count,sides,nrings) in zip(("lower","upper"),layout):
            per=2+sides*nrings
            kernels=positions[offset:offset+per*count].reshape((count,per,3))
            placed.extend(kernels[:,:2])
            offset+=per*count
            ends=kernels[:,:2,:2]
            axis=ends[:,1]-ends[:,0]
            axis/=np.linalg.norm(axis,axis=1)[:,None]
            cross=np.stack((-axis[:,1],axis[:,0]),axis=1)
            coords=kernels[:,2:,:2].reshape((count,nrings,sides,2))
            widths=np.ptp(np.einsum("nrsc,nc->nrs",coords,cross),axis=2)
            arguments=({"lower":(-.58,.56),"upper":(-.70,-.02,.65)}[label] if version=="824"
                       else (LOWER if label=="lower" else UPPER))
            ratios=[]; distances=[]
            for sign in (-1.,1.):
                for sample in widths:
                    width=profile_width(arguments,sample,sign*.90)
                    ratios.append(width/max(sample))
                    distances.append(width*10.)
            results[label]=dict(
                medianEndDiameterMmAt90PercentHalfLength=round(float(np.median(distances)),3),
                medianEndToMiddleWidthRatio=round(float(np.median(ratios)),4))
        assert offset==len(positions)
        anchors.append(np.asarray(placed))
        sharp=mesh.attributes.get("sharp_edge")
        marked=int(sum(v.value for v in sharp.data)) if sharp else 0
        results.update(analyticCustomNormals=mesh.has_custom_normals,markedSharpEdges=marked)
        measurements[version]=results
    delta=np.abs(anchors[0]-anchors[1])
    assert float(delta.max())<.00004,float(delta.max())
    proof=dict(kernelCount=len(anchors[0]),commonAxialEndpoints=len(anchors[0])*2,
               maximumIndividualEndpointDriftMm=round(float(delta.max())*10,6),storedMeshMeasurements=measurements)
    dest=root/"K01Breakfast825/model/kernel-profile.json"
    dest.write_text(json.dumps(proof,indent=2),encoding="utf8")
    print("Verified kernel endpoints and round shoulders",proof,flush=True)


if __name__=="__main__":
    inspect_files()
