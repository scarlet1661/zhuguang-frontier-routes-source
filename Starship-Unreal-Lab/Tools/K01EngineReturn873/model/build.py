"""Join both nozzle brows, louver jambs and side strakes along registered sections, in ship cm."""
from pathlib import Path
import sys,json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from sections import canopy,edges
from return_scene import prior, OUT
from K01EngineShell872.model.build import divide,folded_face,unit
io=prior.io
JOIN=-917.
CUT=603.5
BASE='K01EngineShell872'

def section(pts,side):
    return np.column_stack((pts[:,0],side*pts[:,1],pts[:,2]))

def original(key):
    m,r,uv=prior.load(BASE,key)
    f=np.asarray(m.faces);s=np.asarray(list(r['slotAssets']))[m.slots]
    return m,r,uv,f,s

def add_clipped(out,f,slot,splits):
    rest=f
    for d in splits:
        if rest is None:break
        rest,keep=divide(rest,d(rest))
        if keep is not None:out.add(keep,slot)
    # The last intersection is the volume replaced by the folded skin.

def source_side(key,side):
    m,row,uv,f,s=original(key);p=f[:,:,:3];ids=prior.islands(p);c=p.mean(1)
    frame=np.isin(ids,np.unique(ids[(s=='K01_SageFrame')&(c[:,0]<-929)&(side*c[:,1]>610)&(c[:,2]<200)]))
    strake=np.isin(ids,np.unique(ids[(s=='K01_PanelPaint')&(c[:,0]<-930)&(side*c[:,1]>610)&(c[:,2]<3)]))
    assert frame.sum()>700 and strake.sum()>250,(key,frame.sum(),strake.sum())
    out=io.Surface()
    for i,t in enumerate(f):
        if frame[i] or strake[i]:
            keep,_=divide(t,t[:,0]-JOIN)
            if keep is not None:out.add(keep,int(m.slots[i]))
        else:out.add(t,int(m.slots[i]))
    return out,row,uv,f[frame|strake]

def face_strip(mesh,grid,norms,i,slot):
    for j in range(grid.shape[1]-1):
        ix=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
        f=np.zeros((4,10))
        for k,ij in enumerate(ix):
            f[k,:3]=grid[ij];f[k,3:6]=norms[ij]
        f[:,6:8]=f[:,[0,2]]*.01;f[:,8:10]=f[:,6:8]*.25
        mesh.add(f,slot)

def section_indices(points,start_indices,tol=.12):
    # Keep measured corners but avoid multiplying the FBX's coincident slicing
    # stations through every row. Bound the deviation along the whole sheet.
    count=len(points)
    steps=np.linalg.norm(np.diff(points,axis=0),axis=2).mean(1)
    distance=np.r_[0.,np.cumsum(steps)]
    keep=set([0,count-1,*start_indices])
    def check(a,b):
        if b<=a+1:return
        w=(distance[a+1:b]-distance[a])/max(1.e-10,distance[b]-distance[a])
        chord=points[a]+w[:,None,None]*(points[b]-points[a])
        error=np.linalg.norm(points[a+1:b]-chord,axis=2).max(1)
        ix=int(np.argmax(error))
        if error[ix]>tol:k=a+1+ix
        elif distance[b]-distance[a]>32.:k=a+1+int(np.argmin(abs(w-.5)))
        else:return
        keep.add(k);check(a,k);check(k,b)
    fixed=sorted(keep)
    for a,b in zip(fixed,fixed[1:]):check(a,b)
    return sorted(keep)

def make_wrap(side,visor,oldframe,body,mat,cheek,cs):
    # Develop the outside sheet between two surveyed cuts: a spanwise cut on the
    # intact ivory brow and a vertical station through the outer louver casting.
    cap=prior.tree(visor)
    edge=edges(visor[:,:,:3],1,side*CUT)
    # Retain the actual tessellation knots, so there are no straight chords across
    # the crown or through the original recessed service pocket.
    topfaces=visor[visor[:,:,5].mean(1)>.20]
    topknots=edges(topfaces[:,:,:3],1,side*CUT)
    back=topknots[:,0].min()
    xs=np.unique(np.r_[back,JOIN,topknots[:,0],np.arange(back+3,JOIN,6)])
    xs=xs[(xs>=back)&(xs<=JOIN)]
    xs=xs[np.r_[True,np.diff(xs)>.012]]
    xs[-1]=JOIN
    u=(xs-back)/(JOIN-back)
    def hood_hit(x,y):
        p=cap.ray_cast((max(x,back+.03),side*y,460),(0,0,-1))[0]
        return p.z if p else None
    top=np.array([hood_hit(x,CUT) for x in xs],dtype=float)
    assert np.isfinite(top).all()
    t_station=prior.tree(np.concatenate((oldframe,visor)))
    def rail_depth(z):
        p=t_station.ray_cast((JOIN+.005,side*760,z),(0,-side,0))[0]
        return abs(p.y) if p and abs(p.y)>600 else np.nan
    cut_points=edges(oldframe[:,:,:3],0,JOIN)
    zknots=np.unique(np.round(cut_points[:,2],3))
    major=[-40,-36,-30,-26,-12,0,4,8.85,10,14,28,51,86,118,145,164,180,197,210,222]
    zs=np.unique(np.r_[major,zknots[(zknots>-40)&(zknots<222)]])
    zs=zs[np.r_[True,np.diff(zs)>.035]]
    z_end=222.
    def row(x0,z,yr,ye):
        # Match the casting's outboard tangent at its fore edge and retain a
        # soft outside turn at the aft edge down the side of the nozzle.
        x=x0+(JOIN-x0)*u
        half=u*u*(3-2*u)
        y=yr+(ye-yr)*(.48*u+.52*half)-2.4*np.exp(-u/.055)
        return np.column_stack((x,side*y,np.full(len(x),z)))
    low=[];lower_mats=[]
    for z in zs:
        x0=np.interp(z,[-40,-28,0,44,115,152,175,197,222],[-1041,-1054,-1064,-1068,-1068,-1070,-1078,-1093,-1114])
        # This is a formed strake: take its actual outer radius and underside
        # to the aft heel on both sides, including the small top return.
        ye=rail_depth(np.clip(z,-39.98,221.99))
        if not np.isfinite(ye):ye=np.interp(z,[-40,-30,-26,4,9,18,222],[642,656,662,662,659,656.4,656.4])
        yr=np.interp(z,[-40,-31,-24,0,5,11,48,135,180,222],[618,626,631,633,633,631,632,632,633,630])
        low.append(row(x0,z,yr,ye))
        lower_mats.append('foot' if z<8.9 else 'wall')
    # A continuous rolled bend. The lower web, white shoulder and the thin paint
    # division use the same position and normal field, including on the far side.
    first=np.column_stack((xs,side*np.full(len(xs),CUT),top))
    last=low[-1]
    slope=np.array([(hood_hit(x,CUT-.8) or z)-z for x,z in zip(xs,top)])/.8
    slope=np.clip(slope,.27,1.3)
    p1=first.copy();p1[:,1]+=side*15.;p1[:,2]-=15.*slope
    p2=last.copy();p2[:,2]+=19.;p2[:,0]-=(1-u)*15.;p2[:,1]-=side*1.1
    # The receiving station of the next bay is the unmodified casting and hood.
    # Locally follow its real cross-section at all changes of tangent.
    qknots=np.linspace(0,1,22)
    capz=top[-1]
    for z in np.r_[cut_points[:,2], edges(visor[:,:,:3],0,JOIN)[:,2]]:
        if z_end+.08<z<capz-.08:
            # invert monotone Bezier height at the joining station
            tt=np.linspace(0,1,401)
            zz=first[-1,2]*(1-tt)**3+3*p1[-1,2]*tt*(1-tt)**2+3*p2[-1,2]*tt**2*(1-tt)+z_end*tt**3
            qknots=np.r_[qknots,np.interp(z,zz[::-1],tt[::-1])]
    qknots=np.sort(qknots);qknots=qknots[np.r_[True,np.diff(qknots)>.003]]
    if qknots[-1]<.9999:qknots=np.r_[qknots,1.]
    bend=[]
    for q in qknots:
        p=first*(1-q)**3+3*p1*q*(1-q)**2+3*p2*q*q*(1-q)+last*q**3
        yend=rail_depth(p[-1,2])
        if np.isfinite(yend):
            p[:,1]+=side*(yend-abs(p[-1,1]))*prior.smooth((u-.75)/.25)*prior.smooth(q/.09)
        bend.append(p)
    grid=np.array(low[:-1]+bend[::-1])
    # Blend the two longitudinal sheet normals at the existing rail end.
    ez=np.gradient(grid,axis=0);ex=np.gradient(grid,u,axis=1)
    normals=unit(np.cross(ez,ex))*side
    ivory=np.r_[.5*(zs[:-1]+zs[1:])<8.85,qknots[::-1][:-1]<=.60]
    rows=section_indices(grid,np.flatnonzero(ivory[1:]!=ivory[:-1])+1)
    cols=section_indices(grid.transpose(1,0,2),[])
    grid=grid[np.ix_(rows,cols)];normals=normals[np.ix_(rows,cols)]
    for i,k in enumerate(rows[:-1]):
        if ivory[k]:face_strip(body,grid,normals,i,mat['K01_Ivory'])
        else:face_strip(cheek,grid,normals,i,cs['K01_SageFrame'])
    # Close the real reveal to the graphite liner. It stays tucked inside the
    # body by the exhaust ring and meets the retained underside at the cut.
    left=grid[:,0].copy();liner=left.copy()
    liner[:,0]+=5
    liner[:,1]-=side*np.interp(left[:,2],[-40,25,55,115,165,222,260],[6,5,3,3,5,10,13])
    liner[:,2]-=np.interp(left[:,2],[204,253],[0,10])
    fraction=prior.smooth((left[:,2]-203)/(left[-1,2]-203))
    liner[:,0]=(1-fraction)*liner[:,0]+fraction*left[:,0]
    liner[:,1]=(1-fraction)*liner[:,1]+fraction*left[:,1]
    liner[:,2]=(1-fraction)*liner[:,2]+fraction*(left[:,2]-12.5)
    for a,b,c,d in zip(left,left[1:],liner[1:],liner):
        folded_face(cheek,[a,b,c,d],[-1,0,0],cs['K01_CastSlate'])
    under=grid[0].copy();under[:,1]-=side*12.;under[:,2]+=2
    for j in range(len(cols)-1):
        folded_face(cheek,[grid[0,j],grid[0,j+1],under[j+1],under[j]],[0,0,-1],cs['K01_LipShade'])
    # Fill the thickness of the white rear end between its top skin and old liner.
    end=grid[-1,0]; e=liner[-1].copy();e[1]=side*CUT;e[2]=end[2]-12.7
    folded_face(cheek,[end,liner[-1],e],[-1,0,0],cs['K01_CastSlate'])
    return dict(crownStations=len(cols),verticalStations=len(rows),sectionSimplificationCm=.12,crownJoinYCm=CUT,frameJoinXCm=JOIN)

def make():
    m,row,uv,f,s,is_cap=canopy()
    p=f[:,:,:3];c=p.mean(1);g=prior.islands(p)
    # The old short rail ends halfway across the new jamb. The strake is now
    # formed in one piece to the retaining edge on the stock louver surround.
    sill=np.isin(g,np.unique(g[(c[:,0]<-944)&(c[:,0]>-972)&(abs(c[:,1])>617)&(c[:,2]<8)&(c[:,2]>-39)]))
    body=io.Surface();mat={k:i for i,k in enumerate(row['slotAssets'])}
    for i,t in enumerate(f):
        if sill[i]:continue
        if is_cap[i]:
            side=np.sign(t[0,1]);add_clipped(body,t,int(m.slots[i]),[lambda p:JOIN-p[:,0],lambda p:side*p[:,1]-CUT])
        else:body.add(t,int(m.slots[i]))
    parts={};audit={};sources={}
    def save(k,mesh,spec,channels):
        io.HERE=HERE;io.ORIGINS[k]=np.asarray(spec['pivotCm']);io.ASSET=spec['asset'].split('/Meshes/')[0]
        assert set(mesh.slots)==set(range(len(spec['slotAssets']))),k
        parts[k]=io.register(k,mesh,spec['slotAssets'],channels,spec['sha256'],dict(sourcePivotCm=spec['pivotCm']))
    for side,k,leg in [(1,'part_02488','part_02479'),(-1,'part_02487','part_02478')]:
        skin,spec,channels,frame=source_side(k,side)
        cm,cr,cu,cf,cs=original(leg);cheek=io.Surface()
        for i,t in enumerate(cf):
            if cs[i] in ('mat_0239','mat_0237'):cheek.add(t,int(cm.slots[i]))
        audit[leg]=make_wrap(side,f[is_cap&(p[:,0,1]*side>0)],frame,body,mat,cheek,{s:i for i,s in enumerate(cr['slotAssets'])})
        sources[k]=(skin,spec,channels);sources[leg]=(cheek,cr,cu)
    sources['part_02484']=(body,row,uv)
    from K01EngineReturn873.model.corner import form
    for side,k,leg in [(1,'part_02488','part_02479'),(-1,'part_02487','part_02478')]:
        audit[leg].update(form(side,sources,'part_02484',leg,k,io,divide,unit))
    from K01EngineReturn873.model.saddle import finish
    for side,k in [(1,'part_02479'),(-1,'part_02478')]:
        audit[k]['saddleFaces']=finish(side,sources,io,divide,unit)
    for k,args in sources.items():save(k,*args)
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=parts),indent=2))
    OUT.mkdir(exist_ok=True,parents=True);(OUT/'joint-sections.json').write_text(json.dumps(audit,indent=2))
if __name__=='__main__':make()
