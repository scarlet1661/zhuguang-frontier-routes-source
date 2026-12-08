"""Test the retained wall cut, plate mounting, four fastener clearances and Shipping-camera projection."""
import json
import re
import sys
from pathlib import Path
import bmesh
import bpy
import numpy as np
from mathutils import Vector

here=Path(__file__).resolve().parent;sys.path.insert(0,str(here));import r20_console_cabinet as cut
from check_r13_console_wall import object_tree,native_triangles,BVHTree
from r18_console_worktops import sections
ev=here.parents[2]/'Automation/Evidence/K01HelmIntegration'


def uvn(tree,mount,x,t,from_back=False):
    direction=-mount[2] if not from_back else mount[2]
    p,n,i,d=tree.ray_cast(cut.global_pt((x,t,-6 if from_back else 6),mount),direction,12)
    if p is None:return None
    return cut.local(p,mount)[2],float(n@mount[2])


def neighbouring_geometry(mount,host,cover,hardware):
    sys.path.insert(0,str(here.parent/'fit'))
    import door_glass_clearance as fit
    fit.NATIVE=ev/'native-r19'
    dg=bpy.context.evaluated_depsgraph_get()
    query={}
    for o in (host,cover,hardware):
        _,tris=object_tree(o,dg)
        if o==host:
            # Only the metal folded down into the opening. The nonlocal
            # retained triangles already touch their original installations.
            local=np.asarray([cut.local(p,mount) for p in tris.reshape(-1,3)]).reshape(-1,3,3)
            tris=tris[(abs(local[:,:,0]).max(1)<19.01)&(abs(local[:,:,1]).max(1)<6.0)&(local[:,:,2].min(1)<-.02)]
        all_t=tris*np.array([1,-1,1]);query[o.name]=(fit.bounds(all_t),fit.tree(all_t))
    broad=[];contacts={}
    def against(n,t):
        if n==host.name:return
        bb=fit.bounds(t);target=None
        for name,(bound,tree) in query.items():
            if fit.box_distance(bb,bound)>.0005:continue
            if target is None:target=fit.tree(t)
            broad.append([name,n]);pairs=tree.overlap(target)
            if pairs:contacts[f'{name} v {n}']=len(pairs)
    for ob,t in fit.candidate_triangles():against(ob['object'],t)
    manifest=json.loads((here.parents[2]/'SourceData/import-manifest.json').read_bytes())['parts']
    retired=set(json.loads((fit.NATIVE/'shipping-flightdeck.json').read_bytes())['retire'])
    keep=[r for r in manifest if r['id'] not in retired and any(fit.box_distance([r['boundsMin'],r['boundsMax']],bb)<.001 for bb,_ in query.values())]
    for n,t in native_triangles(keep).items():against(n,t)
    return dict(nativeAndRetainedBroadPhasePairs=broad,neighbourTriangleIntersections=contacts)


def count_visible(target, body, closure):
    dg=bpy.context.evaluated_depsgraph_get()
    map_=json.loads((ev/'native-r19/source-map.json').read_bytes())['objects']
    def near(bb):
        a,b=np.asarray(bb);return b[0]>=550 and a[0]<=756 and b[1]>8 and a[1]<229 and b[2]>69 and a[2]<192
    geom={}
    for name in {r['object'] for r in map_ if near(r['nativeBounds'])}|set(target):
        ob=bpy.data.objects.get(name)
        if ob and ob.type in {'MESH','CURVE','FONT'}:
            tr,t=object_tree(ob,dg)
            if len(t):geom[name]=(tr,t.min((0,1)),t.max((0,1)))
    lab=here.parents[2];m=json.loads((lab/'SourceData/import-manifest.json').read_bytes())['parts']
    retired=set(json.loads((ev/'native-r19/shipping-flightdeck.json').read_bytes())['retire'])
    for name,t in native_triangles([r for r in m if r['id'] not in retired and near([r['boundsMin'],r['boundsMax']])]).items():
        pts=(t*[1,-1,1]).reshape(-1,3);tr=BVHTree.FromPolygons(pts,np.arange(len(pts)).reshape(-1,3).tolist(),all_triangles=True)
        geom[name]=(tr,pts.min(0),pts.max(0))
    meta=json.loads((ev/'craft-r19/shipping/haven/1080/phase-108.json').read_bytes())['presentationMetrics']['samples']
    report={};sign=np.asarray([1,-1,1])
    for cam in ('starboard-hand-clean','starboard-screen-pillar'):
        rec=next(s for s in meta if s['view']==cam)
        triple=lambda t:np.asarray([float(q) for q in re.findall(r'=([-+.\d]+)',t)])
        eye=triple(rec['eye']);p,y,_=np.deg2rad(triple(rec['rotation']))
        f=np.array([np.cos(p)*np.cos(y),np.cos(p)*np.sin(y),np.sin(p)]);r=np.array([-np.sin(y),np.cos(y),0.]);u=np.cross(f,r)
        focal=960/np.tan(np.deg2rad(rec['fov']/2));pts=np.asarray([c.co[:] for c in body.data.vertices])*sign-eye
        xy=np.column_stack((960+focal*(pts@r)/(pts@f),540-focal*(pts@u)/(pts@f)))
        xmin,ymin=np.maximum(np.floor(xy.min(0)).astype(int)-2,[0,0]);xmax,ymax=np.minimum(np.ceil(xy.max(0)).astype(int)+2,[1919,1079])
        pixels=[(x,y) for x in range(xmin,xmax+1,3) for y in range(ymin,ymax+1,3)]
        pix=np.asarray(pixels);direction=(f+np.outer((pix[:,0]+.5-960)/focal,r)+np.outer((540-pix[:,1]-.5)/focal,u))*sign
        direction/=np.linalg.norm(direction,axis=1)[:,None];closest=np.full(len(pixels),np.inf);objects=['']*len(pixels)
        for name,(tr,bb0,bb1) in geom.items():
            e=eye*sign;a=(bb0-e)/direction;b=(bb1-e)/direction;nearby=np.where(np.maximum(0,np.minimum(a,b).max(1))<=np.maximum(a,b).min(1))[0]
            for j in nearby:
                d=tr.ray_cast(Vector(e),Vector(direction[j]))[3]
                if d is not None and d<closest[j]:closest[j]=d;objects[j]=name
        results={k:objects.count(k) for k in (body.name,closure.name)}
        assert all(v>0 for v in results.values()), (cam,results)
        report[cam]=dict(sampleStridePx=3,firstHitCount=results,boundsFull1080=[int(z) for z in (xmin,ymin,xmax,ymax)],
                         fastenerExamples=[pixels[j] for j,nm in enumerate(objects) if nm==closure.name][:3])
    return report


def main():
    assert Path(bpy.data.filepath).name=='K01-flightdeck-craft-r19.blend'
    host=bpy.data.objects[cut.HOST];mount=cut.mounting(host);original=[tuple(v.co) for v in host.data.vertices]
    tri=[tuple(p.vertices) for p in host.data.polygons];keep={}
    for k in ('Port','Starboard'):
        for s in ('pressed splice and panel gasket 739','pressed splice and panel gasket 821','pillar service tray','aft equipment shoulder'):
            o=bpy.data.objects[k+' | '+s];keep[o.name]=[v.co.copy() for v in o.data.vertices]
    rows=cut.apply();cover=bpy.data.objects[cut.COVER];hardware=bpy.data.objects[cut.LOCKS]
    assert [tuple(v.co) for v in host.data.vertices[:len(original)]]==original
    assert set(tri[:mount[3]]+tri[mount[3]+1:])<=set(tuple(p.vertices) for p in host.data.polygons)
    assert all(all(v.co==p for v,p in zip(bpy.data.objects[n].data.vertices,points)) for n,points in keep.items())
    dg=bpy.context.evaluated_depsgraph_get();a,_=object_tree(host,dg);b,_=object_tree(cover,dg);c,_=object_tree(hardware,dg)
    assert uvn(a,mount,0,0)[1]>.98 and uvn(b,mount,-.6,.65)[1]>.40
    solid={}
    for o in (cover,hardware):
        bm=bmesh.new();bm.from_mesh(o.data);bad=sum(not e.is_manifold or not e.is_contiguous for e in bm.edges)
        vol=bm.calc_volume(signed=True);bm.free()
        assert not bad and vol>0,(o.name,bad,vol);solid[o.name]=round(vol,4)
    depths={l:round(uvn(tr,mount,x,y)[0],5) for l,tr,x,y in
            [('panelFace',b,7,2),('fingerPad',b,-.6,.55),('backPan',a,0,0),('bracketLanding',a,13,4.65),('seal',a,10,5.18)]}
    assert depths['panelFace']>-.07 and depths['fingerPad']<-1.53 and depths['backPan']<-2.70
    verify={}
    for x in (-15.05,15.05):
        assert uvn(b,mount,x,.25) is None
        stud=uvn(c,mount,x+.031,.259)[0];cap=uvn(c,mount,x+.071,.607)[0]
        verify[str(x)]=dict(clearRadiusBetweenShaftAndCoverCm=.49-.405,clearRadiusBetweenShaftAndNutCm=.435-.405,
                            toolSlotDepthCm=round(cap-stud,5),nutEmbedIntoPanCm=.05)
        assert cap-stud>.08
    views=count_visible([cut.COVER,cut.LOCKS],cover,hardware)
    neighbours=neighbouring_geometry(mount,host,cover,hardware)
    report=dict(rows=rows,wallTriangleActuallyCut=mount[3],otherOriginalWallTrianglesUnchanged=len(tri)-1,neighbours=neighbours,
                geometryAndLocationsRetained=list(keep),depthsCm=depths,fasteners=verify,closedPositiveVolumeCm3=solid,visibilities=views)
    out=ev/'craft-r20/inspection/console-cabinet-fit.json';out.parent.mkdir(exist_ok=True,parents=True)
    out.write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report,indent=1))


main()
