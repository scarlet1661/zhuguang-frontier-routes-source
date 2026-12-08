"""Cut a matching pair of lateral outlets directly into the two cumulative aft jambs."""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from sites import ROOT,PORTS,SKINS,models
from shoulder_site import io
from Exterior748.model import clip,norm

OUT=ROOT/'Automation/Evidence/K01AftPorts924/model'
CENTER=np.array([-985.,161.]) # x,z; between the exhaust bell and the side service opening
AXES=np.array([[-30.,7.],[3.3,13.6]])
read=lambda path:json.loads(path.read_bytes())

def band(mesh,rings,slot,facing):
    for a,b in zip(rings,rings[1:]):
        for i in range(len(a)):
            j=(i+1)%len(a)
            for pts in ((a[i],a[j],b[j]),(a[i],b[j],b[i])):
                first=len(mesh.slots)
                mesh.facet(pts,facing(i))
                mesh.slots[first:]=[slot]*(len(mesh.slots)-first)

def build():
    meshes,trees=models()
    skin_rows=read(SKINS/'manifest.json')['parts']
    nozzle_rows=read(PORTS/'manifest.json')['parts']
    old_ports=read(PORTS/'stations.json')
    OUT.mkdir(exist_ok=True,parents=True)
    parts={};sites=[];facts={}
    for sign,side,shell,nose in [(-1,'port','part_02478','part_02527'),(1,'starboard','part_02479','part_02528')]:
        axis=np.array([0.,sign,0.])
        skin=skin_rows[shell]
        assert hashlib.sha256((SKINS/skin['fbx']).read_bytes()).hexdigest()==skin['sha256']
        raw,pivot=meshes[shell];mesh=io.read_surface(raw,100,pivot)
        stock=list(skin['slotAssets'].items());materials=dict(stock)
        donor=nozzle_rows[nose]['slotAssets']
        for k,path in donor.items():materials['Jet'+k]=path
        metal0=len(stock)
        def ray(q):
            start=np.array([q[0],sign*800,q[1]])
            hits=sorted((hit[3],k,hit) for k,t in trees.items() if (hit:=t.ray_cast(start,-axis,300))[0] is not None)
            assert hits and hits[0][1]==shell,(shell,q,[k for _,k,_ in hits[:4]])
            return hits[0][2][0][1]*sign
        a=np.arange(64)*(-2*np.pi/64)
        contour=CENTER+np.column_stack([np.cos(a),np.sin(a)])@AXES*1.085
        outer_y=[ray(q) for q in contour]
        y0=min(outer_y)-.75
        original_faces=np.asarray(mesh.faces);original_slots=np.asarray(mesh.slots)
        pos=original_faces[:,:,:3];xz=pos[:,:,[0,2]]
        nearby=(xz.max(1)>=contour.min(0)).all(1)&(xz.min(1)<=contour.max(0)).all(1)&((pos[:,:,1]*sign).max(1)>y0-13)
        result=io.Surface()
        intact=[];seam=[[] for _ in contour];count=0
        edges=np.roll(contour,-1,axis=0)-contour
        lengths=(edges**2).sum(1)
        for idx in np.flatnonzero(nearby):
            tri=original_faces[idx];inside,strips=clip(tri,contour,True)
            if inside is None or len(inside)<3:continue
            intact.append(idx);count+=1
            for strip in strips:result.add(strip,original_slots[idx])
            for p in inside[:,:3]:
                q=p[[0,2]]
                param=((q-contour)*edges).sum(1)/lengths
                residual=np.linalg.norm(q-contour-param[:,None]*edges,axis=1)
                for j in np.flatnonzero((residual<.0005)&(param>=-1e-6)&(param<1.-1e-6)):
                    if abs(p[1]*sign-ray(q))<.03:seam[j].append((param[j],p.copy()))
        assert count and all(seam)
        keep=np.ones(len(pos),bool);keep[intact]=False
        result.faces=list(original_faces[keep])+result.faces
        result.slots=list(original_slots[keep])+result.slots
        boundary=[]
        for e in seam:
            for t,p in sorted(e,key=lambda it:it[0]):
                if not boundary or np.linalg.norm(boundary[-1]-p)>.001:boundary.append(p)
        outer=np.array(boundary)
        planar=outer[:,[0,2]]-CENTER
        def ring(scale,depth):
            q=CENTER+planar*scale/1.085
            return np.column_stack([q[:,0],sign*np.broadcast_to(depth,(len(q),)),q[:,1]])
        toward=lambda i:norm(np.array([-planar[i,0],0.,-planar[i,1]]))
        band(result,[outer,ring(1.045,outer[:,1]*sign-.35),ring(1.005,y0),ring(.972,y0-1.)],metal0+1,lambda i:axis+toward(i))
        band(result,[ring(.972,y0-1.),ring(.968,y0-9.8),ring(.405,y0-10.3)],metal0+2,toward)
        cap=ring(.413,y0-10.55);first=len(result.slots)
        result.facet(cap,axis);result.slots[first:]=[metal0+3]*(len(result.slots)-first)
        # Use exactly the existing fore petal assembly, including cut edges and inner sleeve.
        donor_m,donor_pivot=meshes[nose]
        m=io.read_surface(donor_m,100,donor_pivot)
        original=np.array(next(s['exit'] for s in old_ports if s['name']=='side-'+side))
        basis=np.linalg.solve(np.array([[-24.,18.],[8.,9.]]),AXES)
        affine=np.eye(3);affine[np.ix_([0,2],[0,2])]=basis
        dest=np.array([CENTER[0],sign*y0,CENTER[1]])
        fs=np.asarray(m.faces)
        mask=np.linalg.norm(fs[:,:,:3]-original,axis=2).max(1)<52
        petals=fs[mask].copy()
        petals[:,:,:3]=(petals[:,:,:3]-original)@affine+dest
        petals[:,:,3:6]=norm(petals[:,:,3:6]@np.linalg.inv(affine).T)
        assert mask.sum()>2000 and len(set(np.array(m.slots)[mask]))==4
        result.faces.extend(petals);result.slots.extend(np.array(m.slots)[mask]+metal0)
        io.HERE=OUT;io.ASSET=skin['asset'].split('/Meshes/')[0];io.ORIGINS[shell]=pivot
        parts[shell]=io.register(shell,result,materials,list(raw['UV']),skin['sha256'],dict(sourcePivotCm=pivot.tolist()))
        sites.append(dict(name='aft-side-'+side,exit=dest.tolist(),axis=axis.tolist()))
        facts[shell]=dict(cutTriangles=count,unchangedOutside=len(pos)-count,petalTriangles=int(mask.sum()),rimSamples=len(outer),
                         apertureCm=(2*np.linalg.svd(AXES,compute_uv=False)).round(2).tolist(),lipSetbackCm=round(min(outer_y)-y0,3))
    (OUT/'manifest.json').write_text(json.dumps(dict(parts=parts),indent=2))
    (OUT/'stations.json').write_text(json.dumps(old_ports+sites,indent=2))
    (OUT/'geometry.json').write_text(json.dumps(facts,indent=2))
    print('AFT OUTLETS',sites,facts,flush=True)

if __name__=='__main__':build()

