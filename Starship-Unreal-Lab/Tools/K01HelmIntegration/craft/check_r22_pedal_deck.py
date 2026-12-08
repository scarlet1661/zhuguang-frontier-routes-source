"""Check the original boundary, retained deck clearance and front-facing player rays."""
from collections import Counter,defaultdict
import json
import hashlib
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'fit')]
import door_glass_clearance as fit
import r22_pedal_deck as pedal
from check_r21_cabinet_repair import triple,front_tree,cast,source,EVIDENCE


def vertex(p):return tuple(np.round(p,3))


def edge_keys(t):
    return [(vertex(a),vertex(b)) for a,b in zip(t,np.roll(t,-1,axis=0))]


def reverse_safe(edge):return tuple(sorted(edge))


def effective_edges(tris):
    area=np.linalg.norm(np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]),axis=1)*.5
    links=defaultdict(list)
    for t in tris[area>.01]:
        for e in edge_keys(t):links[reverse_safe(e)].append(e)
    return links


def original_corners(mesh,indices):
    digest=hashlib.sha256()
    for i in indices:
        f=mesh.polygons[i]
        corners=[(tuple(mesh.vertices[mesh.loops[l].vertex_index].co),
                  tuple(round(v,6) for v in mesh.corner_normals[l].vector),
                  tuple(tuple(u.data[l].uv) for u in mesh.uv_layers)) for l in f.loop_indices]
        digest.update(repr((f.material_index,f.use_smooth,corners)).encode())
    return digest.hexdigest()


def main():
    native='--native' in sys.argv
    o=bpy.data.objects[pedal.RACK]
    rows,broken=pedal.geometry(o)
    world=lambda p:np.array(tuple(o.matrix_world@p))*[1,-1,1]
    row_pts=[np.array([world(p) for p in row]) for row in rows]
    gap_edges=[reverse_safe((vertex(a),vertex(b))) for r in (row_pts[0],row_pts[-1]) for a,b in zip(r,r[1:])]
    fit.NATIVE=EVIDENCE/'native-r21'
    old=next(t for r,t in fit.candidate_triangles() if r['object']==pedal.RACK)
    old_count=len(o.data.polygons);old_verts=len(o.data.vertices)
    unchanged=original_corners(o.data,[i for i in range(old_count) if i!=broken])
    pedal.apply()
    preserved=[f.index for f in o.data.polygons if max(f.vertices)<old_verts]
    assert len(preserved)==old_count-1 and original_corners(o.data,preserved)==unchanged,'Unrelated original corner changed'
    new_source=source(o)
    if native:
        fit.NATIVE=EVIDENCE/'native-r22'
        new=next(t for r,t in fit.candidate_triangles() if r['object']==pedal.RACK)
    else:new=new_source
    # Coordinates rounded only for matching the millimetre-scale GLB/Blender
    # conversion. An open edge cannot pass by mere proximity.
    def near(t):return t[(t[:,:,0].min(1)>716)&(t[:,:,0].max(1)<797)&(t[:,:,1].min(1)>84)&
                           (t[:,:,1].max(1)<175)&(t[:,:,2].min(1)>35.95)&(t[:,:,2].max(1)<38.05)]
    group0,group1=near(old),near(new)
    links0=effective_edges(group0);links1=effective_edges(group1)
    # UV-split source vertices can differ by two export ULPs. Re-key the
    # native edges to the closest matching original joint, within 0.002 cm.
    def nearest(links,key):
        if key in links:return links[key]
        matched=[a for a in links if max(np.linalg.norm(np.array(a0)-b0) for a0,b0 in zip(a,key))<.002]
        if len(matched)>1:raise ValueError(('Ambiguous manufactured edge',key))
        return links.get(matched[0],[]) if matched else []
    before=[nearest(links0,e) for e in gap_edges]
    after=[nearest(links1,e) for e in gap_edges]
    assert all(len(z)==1 for z in before),[len(z) for z in before]
    assert all(len(z)==2 and z[0]==z[1][::-1] for z in after),[(i,z) for i,z in enumerate(after) if len(z)!=2 or z[0]!=z[1][::-1]]
    # Polygon 20578 spanned the outside of the concave contour at mid-depth.
    spur=[world(rows[2][i]) for i in (4,5,6)]
    is_spur=lambda t:all(min(np.linalg.norm(t-q,axis=1))<.005 for q in spur)
    assert sum(is_spur(t) for t in group0)==1 and not any(is_spur(t) for t in group1)
    lookup={r['view']:r for r in json.loads((EVIDENCE/'craft-r21/shipping/haven/1080/phase-108.json').read_bytes())['presentationMetrics']['samples']}
    meta=lookup['starboard-screen-pillar'];eye=triple(meta['eye']);pitch,yaw,_=np.deg2rad(triple(meta['rotation']))
    forward=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    right=np.array([-np.sin(yaw),np.cos(yaw),0]);up=np.cross(forward,right);focal=960/np.tan(np.deg2rad(meta['fov']/2))
    bm0,bm1,surface0,surface1=[front_tree(ts,eye) for ts in (old,new,group0,group1)]
    spots={}
    for x,y in ((545,1040),(620,960),(630,960),(507,966),(550,1040),(600,1040),(625,1000),(660,983)):
        ray=Vector(fit.unit(forward+(x+.5-960)/focal*right+(540-y-.5)/focal*up))
        depths=[cast(tr,Vector(eye),ray) for tr in (bm0,bm1)]
        spots[f'{x},{y}']=[float(round(d,3)) if np.isfinite(d) else None for d in depths]
    assert all(spots[k][0] is None and spots[k][1] is not None for k in ('545,1040','620,960')),(spots,'Former slivers')
    assert spots['507,966'][0] is not None and abs(spots['507,966'][0]-spots['507,966'][1])<.005
    assert all(spots[k][1] is None for k in ('600,1040','660,983')),(spots,'Design opening')
    floor_rows=json.loads((here.parents[2]/'SourceData/import-manifest.json').read_bytes())['parts']
    pads=fit.native_triangles([r for r in floor_rows if r['id'] in ('part_00730','part_00731')])
    floor_max=max(float(t[:,:,2].max()) for t in pads.values())
    other_shells={}
    # Check the repaired strip against adjacent pieces across all modules and
    # the unchanged subparts inside its own aggregate.
    added=np.array([min(t.vertices)>=old_verts for t in o.data.loop_triangles])
    extra=new_source[added] if not native else np.array([t for t in group1 if not any(np.max(np.min(np.linalg.norm(t[:,None]-q[None,:],axis=2),axis=1))<.002 for q in group0)])
    assert len(extra)==56,len(extra)
    joined=effective_edges(extra)
    open_strip=[edge for edge,faces in joined.items() if len(faces)==1]
    internal=[faces for faces in joined.values() if len(faces)==2]
    assert len(open_strip)==16 and len(internal)==76 and len(joined)==92
    assert all(f[0]==f[1][::-1] for f in internal),'Inconsistent strip winding'
    bounds=fit.bounds(extra);tree=fit.tree(extra)
    def touches_other(name,t,allow_sewn=False):
        if fit.box_distance(bounds,fit.bounds(t))>.002:return
        for i,j in tree.overlap(fit.tree(t)):
            if np.linalg.norm(np.cross(t[j,1]-t[j,0],t[j,2]-t[j,0]))<.02:continue
            cross=fit.intersection(extra[i],t[j])
            if len(cross)>1 and max(np.linalg.norm(s-cross[0]) for s in cross[1:])>.01:
                if allow_sewn:
                    # Boundary overlap is intentional; both endpoints must lie
                    # along the same real edge of the returned pressing.
                    def edge_distance(point,a,b):
                        ab=b-a;denom=ab@ab
                        return np.linalg.norm(point-a-(np.clip((point-a)@ab/denom,0,1)*ab if denom else 0))
                    if any(all(edge_distance(pt,a,b)<.003 for pt in cross) for a,b in zip(extra[i],np.roll(extra[i],-1,axis=0))):
                        continue
                other_shells[name]=[i,j];break
    for row,t in fit.candidate_triangles():
        if row['object']!=pedal.RACK:touches_other(row['object'],t)
    keep=np.array([not is_spur(t) for t in group0])
    touches_other('existing pedal geometry',group0[keep],True)
    geometry_external=old[(old[:,:,2].min(1)<35.95)|(old[:,:,2].max(1)>38.05)|
                          (old[:,:,1].min(1)<84)|(old[:,:,1].max(1)>175)|
                          (old[:,:,0].min(1)<716)|(old[:,:,0].max(1)>797)]
    touches_other('adjacent rack structure',geometry_external)
    retired=set(json.loads((EVIDENCE/'native-r21/shipping-flightdeck.json').read_bytes())['retire'])
    relevant=[r for r in floor_rows if r['id'] not in retired and
              fit.box_distance(bounds,[r['boundsMin'],r['boundsMax']])<.002]
    for name,t in fit.native_triangles(relevant).items():touches_other(name,t)
    assert not other_shells,other_shells
    data=dict(run='final GLB' if native else 'editable R21 with repair',aggregate=pedal.RACK,
              meshTopBottomCm=[38,36],crestHeightCm=37,oldExposedSkinEdges=len(before),
              sewnSkinEdgesWithOppositeWinding=len(after),pairedInternalEdges=len(internal),
              newBevelFaces=len(extra),falseOutsideSheetAreaCm2=131.25,
              assemblyCrossings=other_shells,unchangedSourceFaces=old_count-1,survivingCornerDigest=unchanged,
              retainedHullBroadPhaseParts=[r['id'] for r in relevant],originalHullFloorMaxZCm=floor_max,
              minRepairZCm=float(extra[:,:,2].min()),repairClearOfHullFloorAtLeastCm=float(extra[:,:,2].min()-floor_max),
              frontfaceRackDepths_R21_R22_cm=spots)
    dest=EVIDENCE/'craft-r22/inspection'/('pedal-native.json' if native else 'pedal-source.json');dest.parent.mkdir(exist_ok=True,parents=True)
    dest.write_text(json.dumps(data,indent=2),encoding='utf8');print(json.dumps(data))


if __name__=='__main__':main()
