"""B7 seat against the B6-R1 native assembly, using the reopened B7 LOD0 triangles."""
from collections import defaultdict
import math
import sys

import numpy as np

from scope import ART, BASE, EV, HERE, LAB, OUT, PACK, PART, read, sha, write

sys.path.insert(0, str(HERE.parent / 'TL26Survey'))
from measure import native_function, transform
from plan import about

CREW = 'SM_TL26_Interior_Crew'
HEAD = 'SM_TL26_Probe_Head'
GLASS = 'SM_TL26_Glass'
BASE_DATA = ART/'staging-p0/data'
REPORT = OUT/'geometry'


def triangles(mesh):
    return np.ascontiguousarray(np.asarray(mesh['points'], dtype=float)[np.asarray(mesh['indices']).reshape(-1, 3)])


def polygon_memberships(selections):
    """Use author names only for describing faces. Distances come from the native triangles."""
    records = np.load(ART/PACK/'data/pieces.npz', allow_pickle=False)
    offsets = np.r_[0, np.cumsum(records['n'])]
    face_indices = np.flatnonzero(np.isin(records['part'], list(selections)))
    result = defaultdict(list)
    for i in face_indices:
        name, label = str(records['part'][i]), str(records['piece'][i])
        if selections[name](label):
            result[name].append((label, records['pts'][offsets[i]:offsets[i+1]]))
    return result


def label_triangles(tris, polygons):
    pts, inverse = np.unique(tris.reshape(-1,3), axis=0, return_inverse=True)
    owners = [set() for _ in pts]
    for i, (_, corners) in enumerate(polygons):
        lo, hi = corners.min(0)-.005, corners.max(0)+.005
        nearby = np.flatnonzero(((pts >= lo) & (pts <= hi)).all(1))
        if not len(nearby):
            continue
        close = (np.sum((pts[nearby,None,:]-corners[None,:,:])**2, axis=2).min(1) < .005**2)
        for k in nearby[close]:
            owners[k].add(i)
    out = []
    for a,b,c in inverse.reshape(-1, 3):
        names = sorted({polygons[x][0] for x in owners[a] & owners[b] & owners[c]})
        out.append('+'.join(names))
    return np.asarray(out)


def audit_fbx(files):
    # Decode the frozen FBX record tree; compare complete corner signatures including both UVs.
    sys.path.insert(0, str(ART/PACK/'source'))
    from b2_kit import read_fbx
    sets, vertices, metadata = {}, {}, {}
    for state, path in files.items():
        faces, meta, verts = read_fbx(str(path))
        sets[state] = {tuple(np.roll(p,-min(range(len(p)),key=lambda i:tuple(p[i])),axis=0).flatten()):p for p in faces}
        vertices[state] = verts * [1,-1,1]
        metadata[state] = meta
    assert metadata['old'] == metadata['new']
    shared = sorted(sets['old'].keys() & sets['new'].keys())
    groups = defaultdict(list)
    for key in shared:
        p = sets['old'][key][:,:3]*[1,-1,1]
        groups['port' if p[:,1].mean() < -230 else 'starboard'].append(p)
    out = {}
    for side, polys in groups.items():
        verts=np.concatenate(polys)
        out[side] = dict(identicalPolygons=len(polys),bounds=[verts.min(0).tolist(),verts.max(0).tolist()])
    assert len(shared)==10 and set(groups)=={'port','starboard'}
    return vertices,out


def sight(native, eye, zone, matrices, drawn):
    points = [np.asarray(zone['centre'])+[dx,dy,0] for dx in np.linspace(-zone['halfX'],zone['halfX'],9) for dy in np.linspace(-zone['halfY'],zone['halfY'],9)]
    mesh=[]; tags=[]
    for name, tri in native.items():
        if name == GLASS or (name==PART and not drawn):
            continue
        mesh.append(transform(tri,matrices[name]) if name in matrices else tri)
        tags.extend([name]*len(tri))
    tris=np.concatenate(mesh); names=np.asarray(tags)
    a=tris[:,0]; e=tris[:,1]-a; f=tris[:,2]-a; off=eye-a; q=np.cross(off,e)
    blocked={}
    for index, target in enumerate(points):
        delta=target-eye; length=np.linalg.norm(delta); direction=delta/length
        h=np.cross(direction,f); det=np.einsum('ij,ij->i',e,h)
        inv=np.divide(1,det,out=np.zeros_like(det),where=np.abs(det)>1e-9)
        u=np.einsum('ij,ij->i',off,h)*inv; v=np.einsum('ij,j->i',q,direction)*inv; d=np.einsum('ij,ij->i',f,q)*inv
        accepted=(np.abs(det)>1e-9)&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(d>.001)&(d<length-1.)
        if accepted.any():
            i=int(np.argmin(np.where(accepted,d,np.inf)))
            blocked[index]=dict(part=str(names[i]),pointCm=target.tolist(),firstDistanceCm=float(d[i]))
    return dict(visible=81-len(blocked),blocked=blocked)


def run():
    select=read(OUT/'selection.json')
    raw=read(BASE/'after/native-geometry.json'); delta=read(OUT/'native-delta.json')
    newer=triangles(delta[select['after'][PART]['asset']]); old_parts={k:triangles(v) for k,v in raw.items()}
    assert len(old_parts)==49 and len(newer)==1598 and len(old_parts[PART])==80
    parts=dict(old_parts); parts[PART]=newer
    files={key:ART/select[state][PART]['file'] for key,state in [('old','before'),('new','after')]}
    source,grips=audit_fbx(files)
    errors={}
    for state,tri in [('old',old_parts[PART]),('new',newer)]:
        a=np.unique(source[state],axis=0); b=np.unique(tri.reshape(-1,3),axis=0)
        def directed(x,y):
            return float(max(np.sqrt(np.sum((chunk[:,None,:]-y[None,:,:])**2,axis=2).min(1).max()) for chunk in np.array_split(x,max(1,len(x)//48))))
        errors[state]=max(directed(a,b),directed(b,a)); assert errors[state]<.005
    spec=read(BASE_DATA/'layout.json')['sight']; eye=np.asarray(spec['eye'])
    mechanism_file = EV/'TL26Batch04RampG1b/after/mechanisms.json'
    mechanisms={m['id']:m for m in read(mechanism_file)['mechanisms']}
    m=mechanisms['helm_seat']; angle=float(m['angleDeg']); pivot=np.asarray(m['pivotUECm']); axis=np.asarray(m['axisUE'])
    seat_matrix=lambda a: about(pivot,axis,a)
    assert angle==80 and np.allclose(seat_matrix(angle),m['partTransforms'][PART]['t1'],atol=.0001)
    plan=read(BASE/'after/inspection-plan.json'); box,=[b for b in plan['boxes'] if b['name']=='helm_seat']
    surfaces=polygon_memberships({PART:lambda label:True,CREW:lambda label:label.startswith('helm_')})
    seat_labels=label_triangles(newer,surfaces[PART]); crew_labels=label_triangles(parts[CREW],surfaces[CREW]); assert all(seat_labels)
    dist=native_function()
    groups={str(k):np.ascontiguousarray(parts[CREW][crew_labels==k]) for k in set(crew_labels) if k}
    pedestal=groups['helm_seat_pedestal']
    fixed=dict(parts); del fixed[PART]; fixed[CREW]=np.ascontiguousarray(parts[CREW][crew_labels!='helm_seat_pedestal'])
    radius=max(np.linalg.norm((newer-pivot)[:,:,:2],axis=2).flat)
    low=np.r_[pivot[:2]-radius-100,newer[:,:,2].min()-100]; high=np.r_[pivot[:2]+radius+100,newer[:,:,2].max()+100]
    near=[]; names=[]
    for k,tris in fixed.items():
        relevant=(tris.min(1)<=high).all(1)&(tris.max(1)>=low).all(1)
        near.extend(tris[relevant]); names.extend([k]*int(relevant.sum()))
    near=np.ascontiguousarray(near); rows=[]
    for d in range(81):
        t=transform(newer,seat_matrix(d)); ped=float(dist(t,pedestal)[0]); nearest,i,j=dist(t,near)
        rows.append(dict(deg=d,baseGapCm=ped,otherGapCm=nearest,closestOther=names[j],seatSurface=str(seat_labels[i])))
    row=min(rows,key=lambda o:o['otherGapCm']); travel=float(2*radius*math.sin(math.radians(.25)))
    crossing=[r['deg'] for r in rows if min(r['baseGapCm'],r['otherGapCm'])<1e-6]
    axial=float(newer[:,:,2].min()-pedestal[:,:,2].max())
    write(REPORT/'sweep.json',dict(poses=rows,continuousPedestalAxialGapCm=axial,nearestOther=row,maximumTravelToSampleCm=travel,otherContinuousLowerBoundCm=row['otherGapCm']-travel,overlappingPoseDegrees=crossing))
    assert not crossing and axial>0 and row['otherGapCm']>travel
    sets={'consoleEdge':('helm_console_lip','helm_console_top','helm_console_cheek','helm_console_under','helm_console_knee'),
          'sideLedge':('helm_side_ledge','helm_side_ledge_bracket','helm_side_grip','helm_side_grip_post'),
          'hoodAndScreen':('helm_screen','helm_screen_hood','helm_screen_frame','helm_screen_housing')}
    endpoints={}
    for key,labels in sets.items():
        want=np.isin(crew_labels,labels); target=np.ascontiguousarray(parts[CREW][want]); witnesses=crew_labels[want]
        endpoints[key]={}
        for version,mesh in [('old',old_parts[PART]),('new',newer)]:
            spacing,i,j=dist(transform(mesh,seat_matrix(80)),target);endpoints[key][version]=dict(cm=spacing,target=str(witnesses[j]),seatSurface=str(seat_labels[i]) if version=='new' else None)
    bounds={}
    for version,tri in [('old',old_parts[PART]),('new',newer)]:
        bounds[version]={}
        for d in (0,80):
            t=transform(tri,seat_matrix(d)); lo,hi=t.min(axis=(0,1)), t.max(axis=(0,1))
            bounds[version][d]=dict(min=lo.tolist(),max=hi.tolist(),outsideBoxLowCm=np.maximum(np.asarray(box['min'])-lo,0).tolist(),outsideBoxHighCm=np.maximum(hi-np.asarray(box['max']),0).tolist())
    eye_point=np.broadcast_to(eye,(1,3,3)).astype(float).copy()
    tilted=transform(newer,seat_matrix(angle)); seat_height=float(newer[np.char.startswith(seat_labels,'cushion')][:,:,2].max())
    keepers=dict(pivot=pivot.tolist(),axis=axis.tolist(),t1Deg=angle,seatTopCm=seat_height,eyeCm=eye.tolist(),eyeSurfaceGapCm={0:dist(eye_point,newer)[0],80:dist(eye_point,tilted)[0]},grips=grips,fixedBox=box,boxCount=len(plan['boxes']),seatEnvelopeCm=bounds)
    assert abs(seat_height-48)<.005
    state={PART:seat_matrix(angle),**{k:np.array(mat) for k,mat in mechanisms['probe']['poses']['sample']['partTransforms'].items()},**{k:np.array(v['t1']) for k,v in mechanisms['port_cover']['partTransforms'].items()}}
    placements=ART/'candidate-b3-g2-glovebox-a/data/placements.json'
    followed=dict(state);follow=read(placements)['follow']
    for k,parent in follow.items():
        if k in parts:followed[k]=state[parent]
    sight_cases={}
    for version,meshes in [('B6R1',old_parts),('B7',parts)]:
        sight_cases[version]=sight(meshes,eye,spec['zone'],followed,True)
    sight_cases['B7WithoutSeat']=sight(parts,eye,spec['zone'],followed,False)
    sight_cases['B7AuthoredAttachmentsAtRest']=sight(parts,eye,spec['zone'],state,True)
    assert sight_cases['B7']==sight_cases['B6R1']==sight_cases['B7WithoutSeat']
    write(REPORT/'pilot-sight.json',dict(grid='x outer, y inner: 0..80; transparent glass excluded; 1 cm target tolerance',shipEyeCm=eye.tolist(),zone=spec['zone'],follow={k:v for k,v in follow.items() if k in parts},cases=sight_cases))
    out=dict(source='native LOD0 after editor reopen, cm; full B6-R1 assembly with the B7 seat delta. 81 one-degree samples, plus analytic motion bound.',inputs={str(p.relative_to(LAB.parent)):sha(p) for p in [*files.values(),BASE/'after/native-geometry.json',OUT/'native-delta.json',mechanism_file,placements,BASE/'after/inspection-plan.json']},parts=len(parts),rawToNativeMaxSymmetricVertexErrorCm=errors,keepers=keepers,clearanceAt80Cm=endpoints,sweep=dict(poses=len(rows),overlappingPoseDegrees=crossing,pedestalAxialLowerBoundCm=axial,otherContinuousLowerBoundCm=row['otherGapCm']-travel),sight={k:dict(visible=v['visible'],blockedIndices=list(v['blocked'])) for k,v in sight_cases.items()})
    write(REPORT/'seat-geometry.json',out)
    print(endpoints, out['sweep'],out['sight'],flush=True)


if __name__=='__main__':
    run()
