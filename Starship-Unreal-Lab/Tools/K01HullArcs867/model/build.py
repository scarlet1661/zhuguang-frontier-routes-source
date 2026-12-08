"""Reconstruct curved stretches of the K-01 skin from consecutive, turning surface strips."""
from collections import defaultdict, Counter
from pathlib import Path
from hashlib import sha256
import json, sys
import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0,str(TOOLS))
sys.path.insert(0, str(TOOLS/'K01HullJoints866'))
import survey
from K01Boarding843.model import build as boarding
io = boarding.io
LAB = TOOLS.parent
BASE = 'K01HullJoints866'
EVIDENCE = LAB/'Automation/Evidence/K01HullArcs867'
EPS = 1.e-12

def norm(x):
    return x / np.maximum(np.linalg.norm(x,axis=-1,keepdims=True), EPS)

def census(parts, pivots):
    tree, labels = survey.make_tree(parts,pivots)
    target = np.array([0.,0.,85.])
    seen = Counter()
    for x,y,z in [(1,1,.28),(-1,.72,.36),(1,-1,.28),(-1,-.72,.36),(0,1,0),
                  (0,-1,0),(0,0,1),(0,0,-1),(1,.01,0),(-1,.01,0)]:
        along=norm(np.array([x,y,z]))
        right=norm(np.cross(along, [0,0,1] if abs(z)<.99 else [0,1,0]))
        up=np.cross(right,along)
        for u in np.arange(-1360.,1361.,10.):
            for v in np.arange(-1280.,1281.,10.):
                origin=target+along*3200.+right*u+up*v
                hit=tree.ray_cast(Vector(origin),Vector(-along))[2]
                if hit is not None:
                    seen[labels[hit][0]]+=1
    return seen

def ownership():
    result={}
    folders=['K01ShellMatch830/gear','K01Nozzle832/model','K01Cowl835/model',
             'K01Service838/model','K01Boarding845/model','K01Boarding849/model',
             'K01Access850/model','K01Brow852/model','K01Recess854/model',BASE+'/model']
    for name in folders:
        for key,row in json.loads((TOOLS/name/'manifest.json').read_bytes())['parts'].items():
            short=key[-10:] if key.startswith('batch_') else key
            result[short]=(TOOLS/name,key,row)
    return result

def connected_pairs(parent,i):
    while i!=parent[i]:
        parent[i]=parent[parent[i]]
        i=parent[i]
    return i

def reconstruct(mesh, material_names, glass_land=None):
    faces=np.asarray(mesh.faces); xyz=faces[:,:,:3]
    unique, idx=np.unique(np.round(xyz.reshape(-1,3),3),axis=0,return_inverse=True)
    idx=idx.reshape(-1,3)
    weight=np.ones(len(unique))
    if glass_land is not None:
        distance=np.array([glass_land.find_nearest(Vector(v))[3] for v in unique])
        weight=np.clip((distance-22.)/12.,0.,1.)
        weight=weight**2*(3.-2.*weight)
    crossed=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
    sizes=np.linalg.norm(crossed,axis=1)
    normals=norm(crossed)
    # FBX stores triangle corners independently at UV seams.
    es=defaultdict(list)
    for i,ids in enumerate(idx):
        if sizes[i]<1.e-6: continue
        for j in range(3):
            a,b=ids[j],ids[(j+1)%3]
            if a!=b: es[(min(a,b),max(a,b))].append((i,j))
    parent=list(range(len(faces)))
    for uses in es.values():
        if len(uses)!=2:continue
        (i,_),(j,_)=uses
        if np.dot(normals[i],normals[j])>.999998:
            parent[connected_pairs(parent,i)]=connected_pairs(parent,j)
    panels=np.array([connected_pairs(parent,i) for i in range(len(faces))])
    areas=np.bincount(panels,weights=sizes*.5,minlength=len(faces))
    nearby=defaultdict(set)
    pairs={}
    for edge,uses in es.items():
        if len(uses)!=2:continue
        (i,_),(j,_)=uses
        a,b=panels[i],panels[j]
        if a==b: continue
        d=normals[a]@normals[b]
        if .60<d<.99991 and mesh.slots[i]==mesh.slots[j]:
            nearby[a].add(b);nearby[b].add(a)
            pairs[edge]=(a,b)
    # A chamfer or a hard corner alone cannot qualify. Require opposite
    # tangent changes on either side of a strip, with comparable rates.
    flowing=set()
    curved_panels=set()
    for a,ns in nearby.items():
        ns=sorted(ns);n=normals[a]
        for i,b in enumerate(ns):
            nb=normals[b];db=float(n@nb)
            for c in ns[i+1:]:
                nc=normals[c];dc=float(n@nc)
                if min(1-db,1-dc)<.055*max(1-db,1-dc):continue
                if (nb-db*n)@(nc-dc*n) > -.80*np.sqrt((1-db*db)*(1-dc*dc)):continue
                if areas[a] > 9*max(areas[b],areas[c]):continue
                curved_panels.add(a)
                flowing.update([(min(a,b),max(a,b)),(min(a,c),max(a,c))])
    chains=defaultdict(set)
    for edge,(a,b) in pairs.items():
        if (min(a,b),max(a,b)) not in flowing:continue
        for v in edge:
            chains[(v,a)].add(b);chains[(v,b)].add(a)
    smooth={}
    for v,a in chains:
        if (v,a) in smooth: continue
        group={a};stack=[a]
        while stack:
            grp=stack.pop()
            for other in chains.get((v,grp),()):
                if other not in group: group.add(other); stack.append(other)
        g=list(group)
        # Do not propagate a normal around a tight rolled hem onto its underside.
        for k in g:
            near=[j for j in g if normals[k]@normals[j]>.57]
            flat=[j for j in near if j not in curved_panels and areas[j]>5*max((areas[q] for q in near if q!=j),default=areas[j])]
            if flat:
                smooth[(v,k)]=normals[flat[0]]
                continue
            weights=np.minimum(np.sqrt(np.maximum(areas[near],.001)),4*np.sqrt(max(areas[k],.001)))
            smooth[(v,k)]=norm(np.average(normals[near],axis=0,weights=weights))
    mids={}
    for edge,uses in es.items():
        if len(uses)>2:continue
        va,vb=edge
        chord=unique[vb]-unique[va];l=np.linalg.norm(chord)
        if l<1.:continue
        ds=[];constraints=[]
        for i,_ in uses:
            a=panels[i];n=normals[i]
            na=smooth.get((va,a),n);nb=smooth.get((vb,a),n)
            corr=((chord@nb)*nb-(chord@na)*na)*.125
            if np.linalg.norm(corr)>.025:
                ds.append(corr)
            else:
                constraints.append(n)
        if not ds:continue
        d=np.mean(ds,axis=0)*min(weight[va],weight[vb])
        for n in constraints: d-=n*(d@n)
        d-=chord*((d@chord)/(l*l))
        mag=np.linalg.norm(d)
        if mag<.075:continue
        # Bound deviations at panel interfaces. Long straight spans behind a
        # narrow curved flange should stay flat between their original seats.
        d*=min(1.,4.5/mag,.065*l/mag)
        mids[edge]=d
    # Limit the derivative of the displacement field in the local surface
    # metric. In thin flange triangles a tiny lateral move can otherwise
    # turn a new face inside out. Both owners use the same constrained edge.
    keys=list(mids)
    mididx={e:i+1 for i,e in enumerate(keys)}
    offsets=np.array([[0.,0.,0.]]+[mids[k] for k in keys])
    mi=np.array([[mididx.get((min(a,b),max(a,b)),0) for a,b in zip(ids,np.roll(ids,-1))] for ids in idx])
    ab=xyz[:,1]-xyz[:,0];ac=xyz[:,2]-xyz[:,0]
    dx=np.maximum(np.linalg.norm(ab,axis=1),1.e-8)
    cx=np.sum(ab*ac,axis=1)/dx;cy=np.maximum(sizes/dx,1.e-8)
    for _ in range(24):
        d0,d1,d2=np.moveaxis(offsets[mi],1,0)
        worst=np.zeros(len(faces))
        for gu,gv in [(d0,d2),(-d0,d1-d0),(d1-d2,-d2)]:
            gx=4*gu/dx[:,None]
            gy=(4*gv-cx[:,None]*gx)/cy[:,None]
            worst=np.maximum(worst,np.sqrt(np.sum(gx*gx+gy*gy,axis=1)))
        if worst.max()<.54: break
        factor=np.ones(len(offsets))
        np.minimum.at(factor,mi.flatten(),np.repeat(np.minimum(1.,.50/np.maximum(.01,worst)),3))
        offsets*=factor[:,None]
    mids={e:offsets[i+1] for i,e in enumerate(keys) if np.linalg.norm(offsets[i+1])>.0001}
    result=io.Surface()
    count=0; peak=0.; trouble=0; maxstretch=0.; changed_by_slot=Counter()
    for i,(f,ids) in enumerate(zip(faces,idx)):
        edges=[(min(ids[j],ids[(j+1)%3]),max(ids[j],ids[(j+1)%3])) for j in range(3)]
        deltas=np.array([mids.get(e,(0.,0.,0.)) for e in edges])
        lengths=np.linalg.norm(deltas,axis=1)

        # Barycentric quadratic patch: its boundary on either incident face
        # uses the same edge displacement even at a material/UV split.
        if max(lengths)<.13 and not any((v,panels[i]) in smooth for v in ids):
            result.faces.append(f);result.slots.append(mesh.slots[i]);continue
        corner_normals=[]
        for j,v in enumerate(ids):
            nn=smooth.get((v,panels[i]))
            old=f[j,3:6]
            normal=(nn if nn@old>=0 else -nn) if nn is not None else old
            corner_normals.append(norm(old+(normal-old)*weight[v]) if weight[v] else old)
        corner_normals=np.array(corner_normals)
        if max(lengths)<.13:
            finished=f.copy();finished[:,3:6]=corner_normals
            result.faces.append(finished);result.slots.append(mesh.slots[i]);continue
        peak=max(peak,float(max(lengths)));count+=1;changed_by_slot[material_names[mesh.slots[i]]]+=1
        def vertex(b):
            k=b[0]*b[1]*deltas[0]+b[1]*b[2]*deltas[1]+b[2]*b[0]*deltas[2]
            q=b@f;q[:3]+=4*k;q[3:6]=norm(b@corner_normals)
            return q
        def tessellate(points,depth):
            # Quadratic midpoint error along any chord can be computed from
            # its barycentric direction alone, including newly created diagonals.
            delta=np.roll(points,-1,axis=0)-points
            deviation=(delta[:,[0]]*delta[:,[1]]*deltas[0]+delta[:,[1]]*delta[:,[2]]*deltas[1]
                       +delta[:,[2]]*delta[:,[0]]*deltas[2])
            split=np.sqrt(np.sum(deviation**2,axis=1))>=.13
            ns=int(sum(split))
            if ns and depth<8:
                if ns==3:
                    a,b,c=points;ab,bc,ca=(a+b)/2,(b+c)/2,(c+a)/2
                    pieces=[[a,ab,ca],[ab,b,bc],[ca,bc,c],[ab,bc,ca]]
                else:
                    k=next(k for k in range(3) if split[k] and (ns==1 or split[(k+1)%3]))
                    a,b,c=np.roll(points,-k,axis=0);ab=(a+b)/2
                    pieces=[[a,ab,c],[ab,b,c]] if ns==1 else [[a,ab,c],[ab,(b+c)/2,c],[ab,b,(b+c)/2]]
                for verts in pieces: yield from tessellate(np.array(verts),depth+1)
            else:
                yield np.array([vertex(v) for v in points])
        for tri in tessellate(np.eye(3),0):
            newn=np.cross(tri[1,:3]-tri[0,:3],tri[2,:3]-tri[0,:3])
            if newn@normals[i]<=0:trouble+=1
            maxstretch=max(maxstretch,float(np.arccos(np.clip(norm(newn)@normals[i],-1,1))))
            result.faces.append(tri);result.slots.append(mesh.slots[i])
    return result,dict(input=len(faces),output=len(result.faces),curvedParents=count,
                       sharedCurvedEdges=len(mids),maxRiseCm=round(peak,3),foldovers=trouble,
                       maxTurnDeg=round(float(np.degrees(maxstretch)),2),materials=dict(changed_by_slot))

def roll_aft_crowns(mesh):
    """Round the wide transverse 'flat-slope-flat' stations of both nozzle hoods.

    The MAIN866 input ends with the two reconstructed canopy ranges. Match
    the exported triangles to the receipt rather than selecting by a box
    that would also include the underlying shoulder, socket and hatch seat.
    """
    import importlib.util
    spec=importlib.util.spec_from_file_location('joint866',TOOLS/BASE/'model/build.py')
    joints=importlib.util.module_from_spec(spec);spec.loader.exec_module(joints)
    original,_,_=joints.data('K01Boarding845',boarding.BODY)
    cowl,table,_=joints.data('K01Cowl835',boarding.BODY)
    from mathutils.kdtree import KDTree
    spatial=KDTree(len(mesh.faces))
    for i,f in enumerate(mesh.faces):
        spatial.insert(Vector(f[:,:3].mean(0)),i)
    spatial.balance()
    selected=set()
    for side,label in [(1,'starboard'),(-1,'port')]:
        span=table['features'][label+'Canopy']
        ids=joints.indices_for(original,cowl,span['firstTriangle'],span['triangles'])
        for f,slot in joints.fair_cap(original,ids,side):
            matches=[]
            for _,i,_dist in spatial.find_range(Vector(f[:,:3].mean(0)),.015):
                if mesh.slots[i]!=slot:continue
                distances=np.linalg.norm(f[:,None,:3]-mesh.faces[i][None,:,:3],axis=2)
                if max(distances.min(0).max(),distances.min(1).max())<.018:matches.append(i)
            assert len(matches)==1,(matches,f[:,:3])
            selected.add(matches[0])
    count=len(selected)
    # Measure the slopes on each side of the main bend on the actual
    # already-fitted skin. The transverse section changes along the ship.
    # A constant bend angle would make a small reverse kink near the lip.
    surface=joints.tree(np.array([mesh.faces[i][:,:3] for i in selected]))
    stations=np.arange(-1136.,-985.,4.)
    slopes={}
    for side in (-1,1):
        for hand in (-1,1):
            observed=[]
            for x in stations:
                zz=[]
                for q in (54.5,56.4,57.7,59.6):
                    hit=surface.ray_cast((float(x),side*(470.+hand*q),560.),(0.,0.,-1.))[0]
                    zz.append(float(hit.z) if hit is not None else np.nan)
                angle=((zz[3]-zz[2])-(zz[1]-zz[0]))/1.9
                observed.append(angle if -1.5<angle<-.12 else np.nan)
            observed=np.asarray(observed)
            good=np.isfinite(observed);assert good.sum()>12
            slopes[(side,hand)]=np.interp(stations,stations[good],observed[good])
    def rounded_kink(t,r):
        return ((t+r)**2/(4*r)-max(0.,t)) if abs(t)<r else 0.
    def warp(p):
        x,y,z=p
        q=abs(abs(y)-470.)
        # A constant-depth smooth butt into the MAIN866 shoulder at the front.
        blend=joints.fade((-929.-x)/66.)
        strength=np.interp(x,stations,slopes[(1 if y>0 else -1,1 if abs(y)>470. else -1)])
        delta=strength*rounded_kink(q-57.,37.)+.23*rounded_kink(q-132.,16.)
        return p+np.array([0.,0.,blend*delta])
    def cut(poly,level):
        left=[];right=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            da=a[1]-level;db=b[1]-level
            if da<=1.e-7:left.append(a)
            if da>=-1.e-7:right.append(a)
            if da*db<0. and min(abs(da),abs(db))>1.e-7:
                m=a+(b-a)*(da/(da-db));left.append(m);right.append(m)
        return [r for r in [left,right] if len(r)>=3]
    knots=sorted({s*(470.+j*q) for s in [-1,1] for j in [-1,1]
                  for q in (*range(20,95,5),*range(116,150,4),57,132)})
    # Place slice planes between existing stations. Cutting within a few
    # microns of an existing vertex produces paper-thin slivers on FBX import.
    existing=np.unique(np.abs(np.array([mesh.faces[i][:,1] for i in selected]).ravel()))
    def separated(y):
        trial=abs(y)+np.linspace(-.7,.7,57)
        best=trial[np.argmax(np.abs(trial[:,None]-existing).min(1))]
        return float(np.copysign(best,y))
    knots=sorted(set(separated(y) for y in knots))
    result=io.Surface();result.faces=[f for i,f in enumerate(mesh.faces) if i not in selected];result.slots=[v for i,v in enumerate(mesh.slots) if i not in selected]
    first=len(result.faces)
    for i in sorted(selected):
        f,slot=mesh.faces[i],mesh.slots[i]
        polys=[list(f)];lo,hi=min(f[:,1]),max(f[:,1])
        for y in knots:
            if lo+1.e-6<y<hi-1.e-6:
                polys=[v for p in polys for v in (cut(p,y) if min(q[1] for q in p)<y-1.e-6 and max(q[1] for q in p)>y+1.e-6 else [p])]
        for poly in polys:
            for j in range(1,len(poly)-1):
                tri=np.array([poly[0],poly[j],poly[j+1]])
                if np.linalg.norm(np.cross(tri[1,:3]-tri[0,:3],tri[2,:3]-tri[0,:3]))<.0001:continue
                joints.transport(tri,warp);result.faces.append(tri);result.slots.append(slot)
    return result,dict(originalCrownFaces=count,roundedCrownFaces=len(result.faces)-first,
                       stationsPerCrown=len(knots)//2,peakProfileCorrectionCm=round(max(float(np.max(abs(q))) for q in slopes.values())*37./4.,3))

def fair_dorsal_finish(mesh,names):
    """Use one normal field over the crowned face of the aft dorsal pressing."""
    from mathutils.kdtree import KDTree
    ix=[];positions=[];face_normals=[]
    for i,(f,slot) in enumerate(zip(mesh.faces,mesh.slots)):
        x,y,z=f[:,:3].mean(0)
        if names[slot]!='K01_Sage' or not (-1143<x<-1018 and abs(y)<272 and z>265):continue
        n=norm(np.cross(f[1,:3]-f[0,:3],f[2,:3]-f[0,:3]))
        if n@f[:,3:6].mean(0)<0:n=-n
        if n[2]<.22:continue
        ix.append(i);positions.append(f[:,:3]);face_normals.append(n)
    positions=np.array(positions);face_normals=np.array(face_normals)
    verts,vi=np.unique(positions.reshape(-1,3).round(3),axis=0,return_inverse=True)
    vi=vi.reshape(-1,3)
    areas=np.linalg.norm(np.cross(positions[:,1]-positions[:,0],positions[:,2]-positions[:,0]),axis=1)
    weights=np.zeros(len(verts));avg=np.zeros_like(verts)
    for j in range(3):
        a=norm(positions[:,(j+1)%3]-positions[:,j]);b=norm(positions[:,(j+2)%3]-positions[:,j])
        w=np.arccos(np.clip(np.sum(a*b,axis=1),-1,1))*np.minimum(1.,areas/1.8)
        np.add.at(avg,vi[:,j],w[:,None]*face_normals);np.add.at(weights,vi[:,j],w)
    avg=norm(avg)
    tree=KDTree(len(verts))
    for i,p in enumerate(verts):tree.insert(Vector(p),i)
    tree.balance()
    fair=avg.copy()
    for i,p in enumerate(verts):
        nb=tree.find_range(Vector(p),27.)
        ids=np.array([j for _,j,_ in nb]);dist=np.array([d for _,_,d in nb])
        w=np.exp(-.5*(dist/12.)**2)*np.clip((avg[ids]@avg[i]-.50)/.40,0,1)*np.minimum(weights[ids],5.)
        if w.sum()>0:fair[i]=norm(np.sum(avg[ids]*w[:,None],axis=0))
    for j,i in enumerate(ix):
        mesh.faces[i][:,3:6]=fair[vi[j]]

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    EVIDENCE.mkdir(parents=True,exist_ok=True)
    source,pivots=survey.assembly(BASE); own=ownership()
    # The experimental MAIN577 casing texture was explicitly rejected. Its
    # author FBX has different UVs. Resolve the installed original for both casings.
    stock_casings=survey.fbx.batch_models(LAB/'SourceData/FBX/batch_013.fbx',{'part_02511','part_02512'})
    source.update(stock_casings)
    raw=source[boarding.FORWARD]
    ix=survey.fbx.triangles(raw)
    pts=(raw['V']*[100,-100,100]+pivots[boarding.FORWARD])[raw['corners'][ix]]
    slots=np.array(raw['slots'])[np.repeat(raw['mat'],raw['sizes']-2)]
    landed=pts[(pts[:,:,0].min(1)>650)&np.isin(slots,['K01_WindowSeal','K01_PressFrame'])]
    assert len(landed)>500
    from mathutils.bvhtree import BVHTree
    glass_land=BVHTree.FromPolygons(landed.reshape(-1,3).tolist(),np.arange(3*len(landed)).reshape(-1,3).tolist(),all_triangles=True)
    seen=census(source,pivots)
    print('Exterior views',dict(seen),flush=True)
    rows={};audit={}
    manifest={r['id']:r for r in json.loads((LAB/'SourceData/import-manifest.json').read_bytes())['parts']}
    for short,raw in source.items():
        if not seen[short]:
            audit[short]={'visibleSamples':0};continue
        # The gangway and extending stair, glass, inner gaskets, emissive drive
        # cores and landing gear mechanisms are separate from the hull skin.
        reason=''
        if short in manifest:
            path=manifest[short]['sourcePath'].lower()
            if 'part_018' in short or int(short[-5:])<2454:
                reason='separate equipment, inner glazing or moving landing assembly'
            if 'drive_core' in path or 'drive_plug' in path:reason='engine luminous core / plug'
        if reason:
            audit[short]={'retained':reason,'visibleSamples':seen[short]};continue
        if short in own:
            folder,key,r=own[short]
            mesh,r,uv,_=boarding.load_mesh(folder,key,np.array(pivots[short]))
            material=r['slotAssets'];parent_sha=r['sha256'];asset=r['asset']
        else:
            source_row=manifest[short];key=Path(source_row['fbx']).stem+'_'+short
            mesh=io.read_surface(raw,100,np.array(pivots[short]));uv=list(raw['UV'])
            material={s:'/Game/Wayfarer/Materials/Instances/MI_'+s for s in raw['slots']}
            parent_sha=sha256((LAB/'SourceData/FBX'/source_row['fbx']).read_bytes()).hexdigest()
            asset='/Game/Wayfarer/Meshes/'+key
            improved=LAB/'Automation/Evidence/Exterior748/fbx'/(short+'.fbx')
            if improved.is_file():
                parent_sha=sha256(improved.read_bytes()).hexdigest()
            if short=='part_02467':
                parent_sha=json.loads((LAB/'Automation/Evidence/K01FacetedShell828/roof/geometry.json').read_bytes())['parts'][short]['sha256']
        input_count=len(mesh.faces)
        crown={}
        if short==boarding.BODY:
            mesh,crown=roll_aft_crowns(mesh)
        has_glass_neighbour=any(np.max(f[:,0])>650 for f in mesh.faces)
        out,stats=reconstruct(mesh,list(material),glass_land if has_glass_neighbour else None)
        if short==boarding.BODY:
            fair_dorsal_finish(out,list(material))
        stats.update(input=input_count,**crown)
        stats['visibleSamples']=seen[short];audit[short]=stats
        print(short,stats,flush=True)
        if not stats['curvedParents']:continue
        if '--audit' in sys.argv:continue
        assert not stats['foldovers'],(short,stats)
        io.HERE=HERE;io.ASSET=asset.split('/Meshes/')[0];io.ORIGINS[key]=np.array(pivots[short])
        row=io.register(key,out,material,uv,parent_sha,dict(sourcePivotCm=list(map(float,pivots[short]))))
        assert row['asset']==asset
        rows[key]=row
    (EVIDENCE/'exterior-curves.json').write_text(json.dumps(audit,indent=2),encoding='utf8')
    if '--audit' not in sys.argv:
        (HERE/'manifest.json').write_text(json.dumps(dict(parts=rows),indent=2),encoding='utf8')
if __name__=='__main__':main()

