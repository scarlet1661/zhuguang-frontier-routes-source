"""Make the selected segmented glazing retainer on the existing MAIN854 sockets."""
from pathlib import Path
import json
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01Recess854.model import build as old

KEY=old.KEY
METAL, RUBBER=old.door.frame.PRESS, old.door.frame.SEAL
# Outer foot, graphite seat, bevels, satin land, inner rolled lip, bonded seal.
BANDS=[RUBBER,RUBBER,RUBBER,METAL,METAL,METAL,METAL,METAL,METAL,METAL,RUBBER,RUBBER]
F=np.array([0,.017,.07,.10,.13,.17,.34,.58,.82,.91,.954,.985,1.])

def interp(s,x,points):
    return np.stack([np.interp(s,x,points[:,k]) for k in range(3)],axis=-1)

def norm(v):
    return v/np.maximum(1e-12,np.linalg.norm(v,axis=-1,keepdims=True))

def station_rows(lo,hi,joints,step):
    grid=np.arange(lo,hi,step)
    for cut in joints:
        grid=grid[np.abs(grid-cut)>1.6]
    return np.unique(np.r_[lo,hi,grid,*[cut+np.array([-1.15,-.44,.44,1.15]) for cut in joints]])

def skin(mesh,grid,hints,station,joints,bands=BANDS):
    """Continuous custom normals within each pressing, hard at the seal and saw cuts."""
    for j,material in enumerate(bands):
        a,b=grid[:,j],grid[:,j+1]
        mid=(a+b)/2
        n=norm(np.cross(b-a,np.gradient(mid,station,axis=0)))
        n*=np.where((n*hints[:,j]).sum(1)>0,1.,-1.)[:,None]
        for i in range(len(station)-1):
            u=(station[i]+station[i+1])/2.
            slot=RUBBER if material==METAL and any(abs(u-cut)<.44 for cut in joints) else material
            q=np.array([a[i],b[i],b[i+1],a[i+1]])
            normals=np.array([n[i],n[i],n[i+1],n[i+1]])
            if material==METAL and any(abs(u-cut)<1.16 for cut in joints):
                face=norm(np.cross(q[1]-q[0],q[3]-q[0]))
                if face@normals[0]<0:face=-face
                normals[:]=face
            uv=np.array([[station[i],j],[station[i],j+1],[station[i+1],j+1],[station[i+1],j]])/70.
            mesh.add(np.column_stack((q,normals,uv,uv)),slot)

def finish_profile(side_weight):
    f=F.copy()
    f[1:6]+=(side_weight-.5)*np.array([.003,.053,.060,.055,.047])
    return f

def get_shape(grid,side_sills):
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(grid[:,14],axis=0),axis=1))]
    uniform=np.linspace(0,arc[-1],round(arc[-1]/1.5)+1)
    cage=np.stack([interp(uniform,arc,grid[:,j]) for j in [3,13,23]],axis=1)
    # Fair the old triangulation as a curve parametrised by physical distance.
    # The inner glazing edge gets the smallest radius so its contact is retained.
    for j,sigma in enumerate((8.5,12.,2.0)):
        w=np.exp(-.5*((uniform[:,None]-uniform[None,:])/sigma)**2)
        cage[:,j]=w@cage[:,j]/w.sum(1)[:,None]
    half=len(uniform)//2
    for sign,sl in side_sills.items():
        sx=sl[:,0,0]
        local=cage[:half] if sign<0 else cage[half:]
        for line in local:
            for p in line:
                influence=np.clip((207-p[2])/15.,0.,1.)
                influence=influence*influence*(3.-2.*influence)
                # Flush mitre shared by both pieces at the jamb foot.
                wall=308.9-.09*(p[0]-742.)
                p[1]=p[1]*(1-influence)+sign*wall*influence
    surface=np.empty((len(uniform),len(F),3))
    for i,(out,mid,inner) in enumerate(cage):
        n=old.datum(mid[1])
        f=finish_profile(abs(n[1]))
        # Broad metal land, narrow rolled edges. The broad strip stays over the liner.
        bend=(mid-.5*(out+inner))@n
        curve=out+(inner-out)*f[:,None]
        curve+=np.outer(4*f*(1-f)*np.clip(bend,-2.8,5.),n)
        offset=np.array([-.45,-.35,-.57,-.45,.58,.92,1.02,1.02,1.,.93,.52,-.18,-.45])
        roof_weight=np.interp(abs(mid[1]),[0,155,189,248,273,291],[.44,.55,1.,1.,.64,0.])
        # Span the hidden carrier shoulders with a fair cylindrical land; keep the
        # original plane at both lips. A broad crown avoids printing the host facets.
        allowance=4.8*roof_weight*np.sin(np.pi*f)**1.14
        curve+=np.outer(offset+allowance,n)
        surface[i]=curve
    return uniform,surface

def bed_edges(mesh,points,normals,carrier):
    # Close the outside and the glazing-side return against the real socket.
    # At a grazing camera angle an open, one-sided strip otherwise silhouettes
    # as a hairline above the cheek.
    backing=old.door.frame.base.Forward.__new__(old.door.frame.base.Forward)
    backing.mesh=mesh
    under=points.copy()
    for j in range(points.shape[1]):
        for i,(p,n) in enumerate(zip(points[:,j],normals[:,j])):
            hit=carrier.ray_cast(p+n*.1,-n,26.)[0]
            distance=np.dot(p-np.asarray(hit),n) if hit is not None else 10.
            under[i,j]-=n*np.clip(distance+1.,1.3,24.)
    for j in (0,points.shape[1]-1):
        for i in range(len(points)-1):
            q=[points[i,j],points[i+1,j],under[i+1,j],under[i,j]]
            outward=points[i,j]-points[i,j+(1 if j==0 else -1)]
            backing.facet(q,RUBBER,outward)
    # Use back-facing metal on the concealed underside of the two side returns.
    for i in range(len(points)-1):
        if np.max(abs(points[i,:,1]))<260:continue
        for j in range(points.shape[1]-1):
            backing.facet([under[i,j],under[i+1,j],under[i+1,j+1],under[i,j+1]],RUBBER,-normals[i,j])


def make_retainer(mesh,grid,sills,carrier,*,shape=get_shape,bands=BANDS,sill_end=(899.,905.4),heel_raise=0.,toe_sink=3.6,finish_sill=None):
    arc,surface=shape(grid,sills)
    mid=len(arc)//2
    # Each seam runs obliquely across the band rather than following a stock mesh edge.
    profiles=[]
    for j,f in enumerate(F):
        strip=surface[:,j]
        height=180.5+13.7*f+heel_raise*(1-f)
        left=np.interp(height,strip[:25,2],arc[:25])
        right=np.interp(height,strip[-25:,2][::-1],arc[-25:][::-1])
        # Measure on the monotonic span. Axial height also falls again at the
        # central glass edge, so it cannot locate an oblique joint across the rim.
        pos=245.+10*f
        upper_left=np.interp(-pos,strip[12:mid,1],arc[12:mid])
        upper_right=np.interp(-pos,-strip[mid:-12,1][::-1],arc[mid:-12][::-1])
        profiles.append([left,upper_left,upper_right,right])
    anchors=np.asarray(profiles)
    stations=anchors[len(F)//2]
    cuts=[stations[1],stations[2]]
    s=station_rows(stations[0],stations[-1],cuts,2.6)
    panels=[];vectors=[]
    for j,f in enumerate(F):
        t=np.interp(s,stations,anchors[j])
        p=interp(t,arc,surface[:,j])
        ns=np.array([old.datum(y) for y in p[:,1]])
        distance=np.minimum.reduce([abs(s-cut) for cut in cuts]+[s-s[0],s[-1]-s])
        bevel=np.interp(distance,[0,.44,1.15],[.72,.65,0.]) if 3<=j<=10 else np.zeros_like(s)
        p-=bevel[:,None]*ns
        panels.append(p);vectors.append(ns)
    panels=np.stack(panels,axis=1);vectors=np.stack(vectors,axis=1)
    skin(mesh,panels,vectors,s,cuts,bands)
    bed_edges(mesh,panels,vectors,carrier)
    for sign,heel in ((-1,panels[0]),(1,panels[-1])):
        sl=sills[sign]
        xs=sl[:,0,0]
        def section(x,f):
            top=np.interp(x,xs,sl[:,7,2])
            width=np.interp(x,[738,790,864,887,898,907],[16,21,21,20,15,8])
            z=top-(1-f)*width
            y=np.interp(x,xs,abs(sl[:,4,1]))
            # Match the cheek's lateral slope through the width of the pressing.
            side_tilt=np.interp(x,[740,792,823,885,906],[.045,.08,.18,.24,.26])
            y+=side_tilt*(top-z-width*.60)
            return np.array([x,sign*y,z])
        s2=station_rows(0.,1.,[],.025)
        s2=np.unique(np.r_[0,.003,.008,.017,s2,1])
        ss=[];ns=[]
        for t in s2:
            section_pts=[]
            for j,f in enumerate(F):
                start=heel[j]
                end_x=(1-f)*sill_end[0]+f*sill_end[1]
                x=start[0]*(1-t)+end_x*t
                ideal=section(x,f)
                # The two inner endpoints stay on the lower glazing edge. The
                # outside line goes straight from the heel to its nose termination.
                ideal[2]=(1-t)*start[2]+t*section(end_x,f)[2]
                if f>.80:
                    mix=np.clip((f-.8)/.2,0.,1.)*np.clip(t/.10,0.,1.)
                    ideal[2]=(1-mix)*ideal[2]+mix*section(x,f)[2]
                ease=np.clip(t/.20,0.,1.);ease=ease*ease*(3-2*ease)
                dy=start[1]-section(start[0],f)[1]
                ideal[1]+=(1-ease)*dy
                profile=np.interp(f,F,[-.7,-.6,-.7,-.45,.56,.9,1.06,1.06,.96,.87,.45,-.1,-.33])
                ideal[1]+=sign*(profile*ease-toe_sink*np.clip((t-.92)/.08,0.,1.)**1.5)
                # Backed cut: one half on each mating piece, both at the same height.
                if 3<=j<=10:
                    ideal[1]-=sign*np.interp(t,[0,.003,.008],[0.,.13,0.])
                section_pts.append(ideal)
            ss.append(section_pts);ns.append(np.tile([0.,sign,0.],(len(F),1)))
        ss=np.asarray(ss)
        np.testing.assert_allclose(ss[0],heel,atol=1e-6)
        sill_bands=BANDS if finish_sill is None else finish_sill(ss,s2,sign,carrier)
        skin(mesh,ss,np.asarray(ns),s2*135,[0.],sill_bands)
    return dict(topJointWidthCm=.88,upperJointCount=2,lowerJointCount=2)

def build(folder=HERE,baseline_folder=old.HERE,make=make_retainer):
    scene,shell,row,uv,rings,_,_=old.old.context()
    support=old.geom.tre([v for k,v in scene.items() if k!=KEY and k not in old.geom.pane])
    lining=old.geom.tre([scene[k] for k in ('part_02242','part_02244')])
    grid,_=old.frame_sections(rings,support,lining)
    old.remove_original_sills(shell)
    shell,_=old.pocket(shell)
    sills={sign:r for r,_,sign in old.sill_sections(scene,shell)}
    from K01Recess854.visibility import overlay
    carriers=scene.copy();overlay(carriers,old.HERE)
    carriers[KEY]=np.asarray(shell.faces)[:,:,:3]
    carrier=old.geom.tre(list(carriers.values()))
    info=make(shell,grid,sills,carrier)
    baseline=json.loads((baseline_folder/'manifest.json').read_bytes())['parts'][KEY]
    io=old.io
    io.HERE=folder;io.ORIGINS[KEY]=np.zeros(3);io.ASSET=baseline['asset'].rsplit('/Meshes/',1)[0]
    row=io.register(KEY,shell,baseline['slotAssets'],uv,baseline['sha256'],dict(sourcePivotCm=[0,0,0]))
    (folder/'manifest.json').write_text(json.dumps(dict(parts={KEY:row},joints=info),indent=2),encoding='utf8')
    print('Retainer B:',row['triangles'],info)

if __name__=='__main__':build()

