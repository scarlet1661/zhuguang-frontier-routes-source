"""Measure the actual R18/R19 pressed rim, bracket bores, mounting feet and pull travel."""
import json
import math
import re
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import r19_crown_landing as fix
ev=here.parents[2]/'Automation/Evidence/K01HelmIntegration'


class Surface:
    def __init__(self,xyz,tri):
        self.xyz=np.asarray(xyz,dtype=float)
        self.tri=np.asarray(tri,dtype=int)
        self.tree=BVHTree.FromPolygons(self.xyz.tolist(),self.tri.tolist(),all_triangles=True)
    def points(self):
        return self.xyz[np.unique(self.tri)]
    def rotated(self,y,angle):
        pivot=np.array([fix.PIVOT_X,y,fix.PIVOT_Z])
        a=math.radians(-angle);c,s=math.cos(a),math.sin(a)
        return Surface((self.xyz-pivot)@np.array([[c,0,-s],[0,1,0],[s,0,c]])+pivot,self.tri)
    def edges(self):
        e=np.vstack((self.tri[:,[0,1]],self.tri[:,[1,2]],self.tri[:,[2,0]]))
        return self.xyz[np.unique(np.sort(e,axis=1),axis=0)]


def surface(obj,group=None):
    verts=obj.data.vertices
    p=np.asarray([list(obj.matrix_world@v.co) for v in verts])
    obj.data.calc_loop_triangles()
    tri=np.asarray([list(f.vertices) for f in obj.data.loop_triangles])
    if group is not None:
        if isinstance(group,str):
            i=obj.vertex_groups[group].index
            use={v.index for v in verts if any(g.group==i for g in v.groups)}
        else: use=set(group)
        tri=tri[np.all(np.isin(tri,list(use)),axis=1)]
    return Surface(p,tri)


def clearance(a,b):
    if a.tree.overlap(b.tree):return 0.
    # Closest features of two triangles are vertex/face or interior edge/edge.
    def near(x,y):return min(y.tree.find_nearest(Vector(v))[3] for v in x.points())
    closest=min(near(a,b),near(b,a))
    eb=b.edges();ebmin=eb.min(1);ebmax=eb.max(1)
    for ea in a.edges():
        nearb=np.where(np.all(ebmin<=ea.max(0)+closest,axis=1)&np.all(ebmax>=ea.min(0)-closest,axis=1))[0]
        if len(nearb)==0:continue
        u=ea[1]-ea[0];segs=eb[nearb];v=segs[:,1]-segs[:,0];w=ea[0]-segs[:,0]
        A=u@u;B=v@u;C=np.sum(v*v,axis=1);D=w@u;E=np.sum(w*v,axis=1)
        den=A*C-B*B; good=abs(den)>1e-15
        with np.errstate(divide='ignore',invalid='ignore'):
            s=(B*E-C*D)/den;t=(A*E-B*D)/den
        good&=(s>0)&(s<1)&(t>0)&(t<1)
        if np.any(good):
            closest=min(closest,float(np.linalg.norm(w[good]+s[good,None]*u-t[good,None]*v[good],axis=1).min()))
    return closest


def hits(a,b):return len(a.tree.overlap(b.tree))


def trace_z(s,x,y):
    return s.tree.ray_cast(Vector((x,y,230)),Vector((0,0,1)),25)[0].z


def continuous_motion(bow,skin,ears,shaft,y):
    # During rotation each vertex follows a circular arc in XZ. Endpoints
    # and the stationary points bound every vertex, hence also every face.
    v=bow.points()-[fix.PIVOT_X,y,fix.PIVOT_Z]
    def interval(A,B):
        rad=np.hypot(A,B)
        minimum=np.where((A<0)&(B<0),-rad,np.minimum(A,B))
        maximum=np.where((A>0)&(B>0),rad,np.maximum(A,B))
        return float(minimum.min()),float(maximum.max())
    xmin,xmax=interval(v[:,0],-v[:,2]);_,zmax=interval(v[:,2],v[:,0])
    box=((xmin+fix.PIVOT_X,xmax+fix.PIVOT_X),(v[:,1].min()+y,v[:,1].max()+y))
    def clip(poly,ax,bound,s):
        out=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            da=(a[ax]-bound)*s;db=(b[ax]-bound)*s
            if da>=0:out.append(a)
            if (da>=0)!=(db>=0):out.append(a+(b-a)*(da/(da-db)))
        return out
    floor=1e6
    for tri in skin.xyz[skin.tri]:
        if any(tri[:,ax].max()<low or tri[:,ax].min()>hi for ax,(low,hi) in enumerate(box)):continue
        poly=list(tri)
        for ax,(low,hi) in enumerate(box):
            poly=clip(poly,ax,low,1);poly=clip(poly,ax,hi,-1)
        if poly:floor=min(floor,min(p[2] for p in poly))
    moving=bow.xyz[bow.tri]-[fix.PIVOT_X,y,fix.PIVOT_Z]
    xz=moving[:,:,[0,2]];edge=np.roll(xz,-1,axis=1)-xz
    segnorm=np.sum(edge*edge,axis=2);t=np.clip(-np.sum(xz*edge,axis=2)/np.maximum(segnorm,1e-24),0,1)
    closest=np.linalg.norm(xz+edge*t[:,:,None],axis=2).min(1)
    cross=edge[:,:,0]*(-xz[:,:,1])-edge[:,:,1]*(-xz[:,:,0])
    # Projected degenerate triangles can be lines. Orient tests only apply
    # to nondegenerate triangle interiors; line distance was computed above.
    nondeg=abs(cross.sum(1))>1e-12
    closest[nondeg&((cross.min(1)>=0)|(cross.max(1)<=0))]=0
    lowY=moving[:,:,1].min(1);highY=moving[:,:,1].max(1)
    def separation(ob):
        value=1e6
        for tri in ob.xyz[ob.tri]-[fix.PIVOT_X,y,fix.PIVOT_Z]:
            through=(lowY<=tri[:,1].max())&(highY>=tri[:,1].min())
            if through.any():
                bound=closest[through].min()-np.hypot(tri[:,0],tri[:,2]).max()
                value=min(value,bound)
        return round(float(value),5)
    result=dict(cupWholeSweptVolumeLowerBoundCm=round(floor-fix.PIVOT_Z-zmax,5),
                radialLowerBoundToPinCm=separation(shaft),
                radialLowerBoundsToBothEarsWhereAxialSpansOverlapCm=[separation(e) for e in ears])
    assert min(result['cupWholeSweptVolumeLowerBoundCm'],result['radialLowerBoundToPinCm'],
               *result['radialLowerBoundsToBothEarsWhereAxialSpansOverlapCm'])>0,result
    return result


def capture_landing():
    obj=bpy.data.objects[fix.SKIN];body=surface(obj,range(2464))
    anchors=[surface(obj,range(i,i+24)) for i in (2464,2488)]
    frame=surface(bpy.data.objects['Crown access | captured perimeter and compression bead'])
    # All rolled perimeter surfaces, both faces. The coat and both draws elsewhere stay put.
    upper=[j for layer in (0,1232) for row in (0,25,26,27) for j in range(layer+row*44,layer+(row+1)*44)]
    rim=surface(obj,upper)
    probe_x=[499.95,500.0,500.2,500.4,500.6,500.8,501.0]
    def tongue(s,sign):
        # Vertical overlap of tongue bottom surface and the existing fixed ledge/upper face.
        result={}
        for x in probe_x:
            z=s.tree.ray_cast(Vector((x,22*sign,239)),Vector((0,0,1)),7)[0]
            back=frame.tree.ray_cast(Vector((x,22*sign,245)),Vector((0,0,-1)),7)[0]
            if z and back:result[str(x)]=round(back.z-z.z,4)
        return dict(intersectingTrianglePairs=hits(s,frame),ledgeContactDepthCm=result)
    return dict(perimeterTriangleCrossings=hits(rim,frame),allMainSheetCrossings=hits(body,frame),
                minimumPerimeterDistanceCm=round(clearance(rim,frame),5),
                tongues=[tongue(a,s) for a,s in zip(anchors,[-1,1])],
                cupFrontZcm=[trace_z(body,563,y) for y in (-22,22)],
                formedBeadFrontZcm=[trace_z(body,532,y) for y in (-17,17)])


def mechanism(name, y):
    obj=bpy.data.objects[name];skin=surface(bpy.data.objects[fix.SKIN],range(2464))
    ears=[surface(obj,t) for t in ('Fixed ear -Y','Fixed ear +Y')]
    bow=surface(obj,'Rotating bow and sleeve');shaft=surface(obj,'Captive pivot spindle')
    bm=bmesh.new();bm.from_mesh(obj.data)
    defects=(sum(not e.is_manifold or not e.is_contiguous for e in bm.edges),sum(not v.link_edges for v in bm.verts))
    bm.free()
    assert defects==(0,0),defects
    body=surface(obj)
    ps=bow.points();rad=np.hypot(ps[:,0]-fix.PIVOT_X,ps[:,2]-fix.PIVOT_Z)
    def radius_at(obj,yoffset):
        p=obj.points();px=p[np.abs(p[:,1]-(y+yoffset))<.0001]
        if len(px)==0:raise ValueError(yoffset)
        r=np.hypot(px[:,0]-fix.PIVOT_X,px[:,2]-fix.PIVOT_Z)
        return r.min(),r.max()
    pinR=radius_at(shaft,fix.EAR_Y+fix.EAR_HALF)[0]
    holes=[radius_at(ear,sign*fix.EAR_Y+.29)[0] for sign,ear in zip((-1.,1.),ears)]
    bushR=radius_at(bow,1.565)[0]
    foot=[];visible=[]
    for e in ears:
        pts=e.points();root=pts[pts[:,2]>242.16]
        embed=[z-trace_z(skin,x,yy) for x,yy,z in root];foot.append([min(embed),max(embed)])
        visible.append(242.12-pts[:,2].min())
    assert max(max(x) for x in foot)<.14 and min(min(x) for x in foot)>.02,foot
    assert all(.02<v-pinR<.04 for v in holes) and .04<bushR-pinR<.06,(holes,pinR,bushR)
    # Test one-degree samples over full accessible pull; bound between-sample
    # motion by the furthest material point. The bore fit is rotational, independent of pose.
    intersectionCounts={k:0 for k in ('cup','eyes','pin')}
    for angle in range(91):
        pose=bow.rotated(y,angle)
        intersectionCounts['cup']+=hits(pose,skin)
        intersectionCounts['eyes']+=sum(hits(pose,e) for e in ears)
        intersectionCounts['pin']+=hits(pose,shaft)
    assert not any(intersectionCounts.values()),intersectionCounts
    report=dict(nonmanifoldEdges=defects[0],unusedVertices=defects[1],
                pinMeasuredDiameterCm=round(2*pinR,5),fixedBoresMeasuredDiameterCm=[round(2*r,5) for r in holes],
                boreMeasuredRadialClearanceCm=[round(r-pinR,5) for r in holes],movingBoreMeasuredDiameterCm=round(2*bushR,5),
                movingBoreRadialClearanceCm=round(bushR-pinR,5),bearingEndplayEachSideCm=round(fix.EAR_Y-fix.EAR_HALF-1.60,5),
                cupEmbedCm=[[round(float(z),5) for z in pair] for pair in foot],
                earExposedHeightFromCupCm=[round(float(z),5) for z in visible],
                sweepDeg=[0,90,1],sweepTriangleCrossings=intersectionCounts,
                analyticContinuousBounds=continuous_motion(bow,skin,ears,shaft,y),stationaryPinToCupCm=round(clearance(shaft,skin),5),
                shutBowToCupCm=round(clearance(bow,skin),5),shutBowToEarCm=round(min(clearance(bow,e) for e in ears),5),
                gripFrontZcm={a:round(float(bow.rotated(y,a).points()[:,2].min()),4) for a in (0,45,90)})
    return report, (bow,shaft,*ears)


def in_view(parts):
    camera_dir=ev/'craft-r18/r17-hatch-full/haven/1080'
    sample=json.loads((camera_dir/'phase-108.json').read_bytes())['presentationMetrics']['samples'][0]
    triple=lambda t:np.asarray([float(v) for v in re.findall(r'=([-+.\d]+)',t)])
    e=triple(sample['eye']);eye=Vector(e*[1,-1,1])
    p,ya,_=np.deg2rad(triple(sample['rotation']));f=np.asarray([np.cos(p)*np.cos(ya),np.cos(p)*np.sin(ya),np.sin(p)])
    r=np.array([-np.sin(ya),np.cos(ya),0]);u=np.cross(f,r);sc=960/np.tan(np.deg2rad(sample['fov']/2))
    skin=surface(bpy.data.objects[fix.SKIN]);result={}
    for angle in (0,45,90):
        for tag,y,surfaces in parts:
            bow,shaft,*ears=surfaces;bow=bow.rotated(y,angle)
            shapes=[bow,shaft,*ears,skin]
            ps=np.concatenate([s.points() for s in shapes[:-1]])*[1,-1,1]-e
            bounds=np.column_stack((960+sc*(ps@r)/(ps@f),540-sc*(ps@u)/(ps@f)))
            rect=[*np.floor(bounds.min(0)).astype(int),*np.ceil(bounds.max(0)).astype(int)]
            counts=[0]*4
            for iy in range(max(0,rect[1]),min(1080,rect[3]+1)):
                for ix in range(max(0,rect[0]),min(1920,rect[2]+1)):
                    ray=Vector((f+(ix+.5-960)/sc*r+(540-iy-.5)/sc*u)*[1,-1,1]).normalized()
                    hit=[s.tree.ray_cast(eye,ray)[3] for s in shapes]
                    xi=min(range(5),key=lambda i:1e9 if hit[i] is None else hit[i])
                    if xi<4 and hit[xi] is not None:counts[xi]+=1
            result[f'{tag}_{angle}']=dict(full1080pBounds=[int(t) for t in rect],cupOcclusionTestedFirstHitPixels=dict(zip(('bow','shaft','earA','earB'),counts)))
    return {'camera':sample['view'],'rotation':sample['rotation'],'sourceEye':sample['eye'],'poses':result}


def main():
    assert Path(bpy.data.filepath).name=='K01-flightdeck-craft-r18.blend'
    before=capture_landing();rows=fix.apply();after=capture_landing()
    assert before['perimeterTriangleCrossings']>0 and after['perimeterTriangleCrossings']==after['allMainSheetCrossings']==0, (before,after)
    assert after['minimumPerimeterDistanceCm']>.05,after
    assert before['tongues']==after['tongues'] and before['formedBeadFrontZcm']==after['formedBeadFrontZcm'] and before['cupFrontZcm']==after['cupFrontZcm']
    data=dict(changed=rows,before=before,after=after,hinges={})
    mechanisms=[]
    for n,y in zip(rows[1:],[-22.,22.]):
        data['hinges'][n],shapes=mechanism(n,y);mechanisms.append((n,y,shapes))
    data['geometryProjection']=in_view(mechanisms)
    out=ev/'craft-r19/inspection/crown-landing.json';out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(data,indent=2),encoding='utf8')
    print(json.dumps(data,indent=1))


main()
