"""Form the service panel directly in the engine deck and return both casings to the sill."""
from pathlib import Path
import sys,json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from scene import prior,OUT
unit,io=prior.unit,prior.io

def rounded(poly,r):
    points=[]
    for i,b in enumerate(poly):
        a,c=poly[i-1],poly[(i+1)%len(poly)]
        points.extend([b+unit(a-b)*r,b+unit(c-b)*r])
    return np.array(points)

def lines(poly):
    e=np.roll(poly,-1,axis=0)-poly
    n=unit(np.column_stack((-e[:,1],e[:,0])))
    return n,np.sum(n*poly,axis=1)

# Coordinates on the machined sheet, measured in the local deck plan.
HATCH=lines(rounded(np.array([[-799.,365.],[-411.,350.],[-425.,441.],[-764.,552.]]),6.))
PULL=lines(rounded(np.array([[-582.,452.],[-554.,443.],[-552.,450.],[-580.,459.]]),1.5))

def distances(poly,coords,side):
    n,b=poly
    return coords[:,:2]*[1,side]@n.T-b

def divide(poly,d):
    if np.min(d)>=-1e-7:return poly,None
    if np.max(d)<=1e-7:return None,poly
    inside=[];outside=[]
    for k,b in enumerate(poly):
        a=poly[k-1];da,db=d[k-1],d[k]
        if da*db < 0:
            p=a+(b-a)*da/(da-db)
            inside.append(p);outside.append(p)
        if db>=0:inside.append(b)
        if db<=0:outside.append(b)
    return np.asarray(inside),np.asarray(outside)

def partition(poly,outline,side,offset):
    n,b=outline
    rest=[]
    for ni,bi in zip(n,b):
        d=(poly[:,:2]*[1,side])@ni-bi-offset
        poly,out=divide(poly,d)
        if out is not None:rest.append(out)
        if poly is None:break
    return rest,poly

def relief(p,side):
    d=np.min(distances(HATCH,p,side),axis=1)
    h=np.interp(d,[0,.55,2.1,3.0],[0,-1.65,-1.65,-.40])
    k=np.min(distances(PULL,p,side),axis=1)
    return h+np.interp(k,[0,1.55,2.75],[0,-1.4,-3.7])

def subdivide_sheet(tri,side):
    stages=[(HATCH,0,'K01_PanelPaint'),(HATCH,.55,'K01_PanelPaint'),(HATCH,2.1,'K01_Plenum'),
            (HATCH,3.0,'K01_Sage'),(PULL,0,'K01_Sage'),(PULL,1.55,'K01_Sage'),(PULL,2.75,'K01_TrimSteel')]
    p=tri
    for border,threshold,mat in stages:
        rest,p=partition(p,border,side,threshold)
        for q in rest:yield q,mat
        if p is None:return
    yield p,'K01_CastSlate'

def add_polygon(mesh,p,slot):
    for j in range(1,len(p)-1):
        f=p[[0,j,j+1]].copy()
        cross=np.cross(f[1,:3]-f[0,:3],f[2,:3]-f[0,:3])
        if np.linalg.norm(cross)<.002:continue
        mesh.add(f,slot)

def cap_termination(side):
    body=prior.load('K01ShoulderJoint871','part_02484')
    m,r,_=body;f=np.asarray(m.faces);s=np.array(list(r['slotAssets']))[m.slots]
    c=f[:,:,:3].mean(1)
    t=prior.tree(f[(s=='K01_Ivory')&(c[:,0]<-765)&(c[:,0]>-1160)&(side*c[:,1]>300)&(c[:,2]>190)])
    ys=np.arange(315,636,4)
    ends=[];heights=[]
    for y in ys:
        hits=[]
        for x in np.arange(-960,-763,1.):
            h=t.ray_cast((x,side*y,430),(0,0,-1))[0]
            if h:hits.append((x,h.z))
        ends.append(hits[-1][0] if hits else -960)
        heights.append(hits[-1][1] if hits else 330.)
    return ys,np.array(ends),np.array(heights)

def shoulder(key,side):
    m,row,uv=prior.load('K01ShoulderJoint871' if side==1 else 'K01HullArcs867',key)
    out=io.Surface();f=np.asarray(m.faces);ss=list(row['slotAssets']);s=np.array(ss)[m.slots];xyz=f[:,:,:3]
    islands=prior.islands(xyz)
    lid=np.isin(islands,np.unique(islands[(s=='K01_Sage')&(xyz[:,:,2].max(1)>330)]))
    apron=(s=='K01_PanelPaint')&(xyz[:,:,2].max(1)>165)
    top=prior.tree(f[apron]);ys,ends,heights=cap_termination(side)
    edgeLift=[]
    for y,x,z in zip(ys,ends,heights):
        old=top.ray_cast((max(-922.,x+1),side*y,425),(0,0,-1))[0]
        edgeLift.append(np.clip(z-old.z-1.0,0,36) if x>-957 and old and old.z>205 else 0.)
    edgeLift=np.convolve(np.pad(edgeLift,(3,3),mode='edge'),np.array([1,2,3,4,3,2,1])/16.,mode='valid')
    def rise(p):
        x=p[:,0];y=side*p[:,1];z=p[:,2]
        end=np.interp(y,ys,ends)
        w=prior.smooth((x+937)/38)*prior.smooth((end+160-x)/160)*prior.smooth((y-326)/55)
        return w*prior.smooth((z-176)/64)*prior.smooth((627-y)/28)*np.interp(y,ys,edgeLift)
    def moved(p):
        q=p.copy();q[:,2]+=rise(p);return q
    # Clear the underlying blank around the pressed deck. Its vertical bulkhead
    # and the louver well are below the affected band.
    def bed(p):
        x,y,z=p.T;y=y*side
        w=prior.smooth((x+916)/65)*prior.smooth((-343-x)/90)*prior.smooth((y-308)/32)*prior.smooth((z-192)/110)
        q=p.copy();q[:,2]-=48*w;return q
    sel=np.isin(s,['mat_0237','mat_0239'])&(xyz[:,:,2].max(1)>192)
    f[sel]=prior.transform(f[sel],bed)
    f[apron]=prior.transform(f[apron],moved)
    # The service opening and its land are pressed from a single sloping plane.
    # Fade the old variable crown outside the opening into the cowl and grille.
    deck=f[apron].copy();v=deck[:,:,:3];x,y,z=v[:,:,0],v[:,:,1]*side,v[:,:,2]
    rim=649.-.373*(x+873.)
    w=prior.smooth((x+852)/48)*prior.smooth((-343-x)/62)*prior.smooth((y-322)/23)*prior.smooth((rim-y)/24)*prior.smooth((z-195)/45)
    z[:]+=w*(338.3-.292*(y-324)-.038*(x+800)-z)
    axis=unit(np.array([.038,.292*side,1.]))
    deck[:,:,3:6]=unit((1-w[:,:,None])*deck[:,:,3:6]+w[:,:,None]*axis)
    f[apron]=deck
    for i,tri in enumerate(f):
        if lid[i]:continue
        if not apron[i]:
            out.add(tri,int(m.slots[i]));continue
        lo=tri[:,:3].min(0);hi=tri[:,:3].max(0)
        if hi[0]<-799 or lo[0]>-411 or np.max(tri[:,1]*side)<349 or np.min(tri[:,1]*side)>553:
            out.add(tri,int(m.slots[i]));continue
        for q,mat in subdivide_sheet(tri,side):
            q=q.copy()
            z=relief(q,side)
            q[:,2]+=z
            if np.ptp(z)>.005 and len(q)>=3:
                cross=np.cross(q[1,:3]-q[0,:3],q[2,:3]-q[0,:3])
                if np.linalg.norm(cross)>.0001:q[:,3:6]=unit(cross)*np.sign(cross@tri[:,3:6].mean(0))
            else:q[:,3:6]=unit(q[:,3:6])
            add_polygon(out,q,ss.index(mat))
    return out,row,uv,dict(removedCoverTriangles=int(lid.sum()),insetCm=.4,clearanceBandCm=2.1)
    
def folded_face(mesh,points,normal,slot):
    p=np.array(points);f=np.zeros((len(p),10));f[:,:3]=p
    norm=np.cross(p[1]-p[0],p[2]-p[0]);norm=unit(norm)
    if norm@normal<0:f=f[::-1].copy();norm=-norm
    f[:,3:6]=norm
    f[:,6:8]=f[:,[0,2]]/100.;f[:,8:]=f[:,6:8]*.25
    add_polygon(mesh,f,slot)

def joint_x(z):
    return -974.+.16*(z+40.)

def trim_sill(key):
    # Fit the existing short rubbing strake to the heel along one transverse die line.
    m,row,uv=prior.load('K01ShoulderJoint871',key)
    f=np.asarray(m.faces);ids=prior.islands(f[:,:,:3]);c=f[:,:,:3].mean(1)
    scope=np.isin(ids,np.unique(ids[(c[:,0]<-944)&(c[:,0]>-1028)&(abs(c[:,1])>617)&(c[:,2]<10)&(c[:,2]>-39)]))
    assert 140<=scope.sum()<=240,scope.sum()
    out=io.Surface()
    for i,t in enumerate(f):
        if scope[i]:
            p,_=divide(t,t[:,0]-joint_x(t[:,2]))
            if p is not None:add_polygon(out,p,int(m.slots[i]))
        else:out.add(t,int(m.slots[i]))
    return out,row,uv,dict(recutOldSillFaces=int(scope.sum()))

def jamb(key,side):
    m,row,uv=prior.load('K01HullArcs867',key)
    out=io.Surface();fs=np.asarray(m.faces);ss=list(row['slotAssets']);s=np.array(ss)[m.slots]
    for i,tri in enumerate(fs):
        if s[i] in ('mat_0239','mat_0237'):out.add(tri,int(m.slots[i]))
    sage=ss.index('K01_SageFrame');dark=ss.index('K01_CastSlate');inner=ss.index('K01_LipShade')
    # Fore stations tuck under the louver frame. The aft rail turns forward at its
    # foot; its outside corner lands on the end of the ivory rubbing strake.
    # Rows are (aft x,z,y / fore x,z,y), in increasing height.
    profile=[
        (-1048,-40,619,joint_x(-40),-40,625),(-1054,-30,625,joint_x(-30),-30,640),
        (-1056,-26,629,joint_x(-26),-26,644),(-1063,4,631,joint_x(4),4,644.2),
        (-1065,8.8,631,joint_x(8.8),8.8,640.9),(-1066,12,631,-938,12,644),
        (-1070,39,631,-930,39,645),(-1072,136,631,-930,136,645),
        (-1079,168,627,-930,168,644),(-1100,199,625,-925,201,641),
        (-1138,235,618,-910,235,636)]
    us=[0,.035,.085,.60,.91,.975,1]
    sections=[]
    for xa,za,ya,xb,zb,yb in profile:
        q=[]
        for u in us:
            # A narrow rolled edge where the exterior sheet turns into the nozzle well.
            y=ya+(yb-ya)*u+np.interp(u,[0,.035,.085,1],[-3.4,-.65,0,0])
            q.append([xa+(xb-xa)*u,side*y,za+(zb-za)*u])
        sections.append(np.array(q))
    top=[]
    for u in us:
        x=-1138+(1138-910)*u
        y=np.interp(x,[-1138,-1080,-1000,-945,-910],[616.8,617.8,620.,623.5,625.])
        # The rolled upper edge is let into the underside of the existing white hood.
        h=np.interp(x,[-1138,-1110,-1080,-1020,-990,-945,-910],[243.5,263.3,269.5,272.,270.,264.4,260.])
        top.append([x,side*y,h])
    sections.append(np.array(top));grid=np.array(sections)
    def face(p,n,mat):folded_face(out,p,np.asarray(n),mat)
    tangents=np.gradient(grid,axis=0)
    across=np.gradient(grid,np.asarray(us),axis=1)
    normals=unit(np.cross(tangents,across))*side
    for i,(a,b) in enumerate(zip(grid,grid[1:])):
        for j in range(len(us)-1):
            corners=[(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
            if side==1:corners.reverse()
            f=np.zeros((4,10))
            for k,idx in enumerate(corners):
                f[k,:3]=grid[idx];f[k,3:6]=normals[idx]
            f[:,6:8]=f[:,[0,2]]/100.;f[:,8:]=f[:,6:8]*.25
            add_polygon(out,f,sage)
    # A tapering graphite return is seen inside the arch, with a genuine shell
    # edge alongside the moving engine's silver band instead of a blind flat cap.
    left=grid[:,0].copy();recess=left.copy()
    recess[:,0]+=8.;recess[:,1]-=side*np.interp(left[:,2],[-40,25,55,115,165,240],[5,5,3.5,3.5,8,16])
    for a,b,c,d in zip(left,left[1:],recess[1:],recess):
        face([a,b,c,d],[-1,0,0],dark)
    foot=grid[0];under=foot.copy();under[:,1]-=side*12;under[:,2]+=3
    for j in range(len(us)-1):face([foot[j],under[j],under[j+1],foot[j+1]],[0,0,-1],dark)
    for edge,normal,material in [(grid[:,-1],[1,0,0],inner),(grid[-1],[0,0,1],inner)]:
        back=edge.copy();back[:,1]-=side*11.
        for j in range(len(edge)-1):face([edge[j],edge[j+1],back[j+1],back[j]],normal,material)
    return out,row,uv,dict(formerFootBottomCm=-78,newFootBottomCm=-40)

def main():
    parts={}
    for k,sign,fn in [('part_02487',-1,shoulder),('part_02488',1,shoulder),
                       ('part_02478',-1,jamb),('part_02479',1,jamb),('part_02484',None,None)]: 
        mesh,row,uv,facts=fn(k,sign) if fn else trim_sill(k)
        io.HERE=HERE;io.ORIGINS[k]=np.asarray(row['pivotCm']);io.ASSET=row['asset'].split('/Meshes/')[0]
        assert set(mesh.slots)==set(range(len(row['slotAssets']))),(k,set(mesh.slots))
        parts[k]=io.register(k,mesh,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=row['pivotCm'],**facts))
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=parts),indent=2))
if __name__=='__main__':main()
