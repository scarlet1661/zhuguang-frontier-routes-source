"""MULLION-50 author-side check. Reads the main project's K01FirstHaul tools
(read only), applies ../mullion50.glaze and measures before / after.
Writes ../check/measure.json and, with an argument, the pictures beside it.

  python -B -X utf8 check50.py [../check/compare.png]
"""
import json,sys,hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
from isolate import OUT
ROOT=OUT/'ue59'
import mullion50 as P
from cladding import foundation,fixed,still
from rib_loft import groups,Skin
T,D,Y,N,B=P.T,P.DOWN,P.SIDE,P.OUT,P.FRAME
NEW=('MullionCap_R','MullionCap_L')
GLASS=('01821','01822','01823')
EYE=np.array([725.,0.,187.])

def digest(L):
    h=hashlib.sha256()
    for s in L:
        h.update(s.name.encode());h.update(np.ascontiguousarray(s.p).tobytes());h.update(np.ascontiguousarray(s.idx).tobytes());h.update(np.ascontiguousarray(s.mat).tobytes())
    return h.hexdigest()
def closed(s):
    q=np.rint(s.xyz*1000).astype('i8')
    e=np.sort(q[:,[[0,1],[1,2],[2,0]]].reshape(-1,2,3),axis=1).reshape(-1,6)
    _,c=np.unique(e,axis=0,return_counts=True)
    return dict(triangles=len(s.idx),edges_used_oddly=int((c%2==1).sum()))
def samples(tri,step=.6):
    out=[tri.reshape(-1,3)]
    for t in tri:
        n=int(max(np.linalg.norm(t[1]-t[0]),np.linalg.norm(t[2]-t[0]))/step)+1
        u,v=np.meshgrid(np.arange(n+1)/n,np.arange(n+1)/n);k=u+v<=1
        out.append(t[0]+u[k][:,None]*(t[1]-t[0])+v[k][:,None]*(t[2]-t[0]))
    return np.concatenate(out)
def near(tri,lo,hi,pad):
    return tri[((tri.max(1)>lo-pad)&(tri.min(1)<hi+pad)).all(1)]
def distance(points,tri):
    best=np.full(len(points),np.inf)
    for A,Bv,C in tri:
        ab=Bv-A;ac=C-A;n=np.cross(ab,ac);nn=n@n
        if nn<1e-16:continue
        ap=points-A
        d1=ap@ab;d2=ap@ac;d00=ab@ab;d01=ab@ac;d11=ac@ac;den=d00*d11-d01*d01
        v=(d11*d1-d01*d2)/den;w=(d00*d2-d01*d1)/den
        ins=(v>=0)&(w>=0)&(v+w<=1)
        d=np.full(len(points),np.inf);d[ins]=np.abs(ap[ins]@n)/np.sqrt(nn)
        for P0,P1 in ((A,Bv),(Bv,C),(C,A)):
            e=P1-P0;t=np.clip(((points-P0)@e)/(e@e),0,1)
            d=np.minimum(d,np.linalg.norm(points-(P0+t[:,None]*e),axis=1))
        best=np.minimum(best,d)
    return best
def crossing(tri,other):
    if not len(tri) or not len(other):return 0
    seg=tri[:,[[0,1],[1,2],[2,0]]].reshape(-1,2,3);hits=0
    for A,Bv,C in other:
        n=np.cross(Bv-A,C-A)
        if n@n<1e-16:continue
        d0=(seg[:,0]-A)@n;d1=(seg[:,1]-A)@n;m=d0*d1<0
        if not m.any():continue
        t=d0[m]/(d0[m]-d1[m]);x=seg[m,0]+t[:,None]*(seg[m,1]-seg[m,0])
        v0=C-A;v1=Bv-A;v2=x-A;a=v0@v0;b=v0@v1;c=v1@v1;dd=v2@v0;ee=v2@v1;den=a*c-b*b
        u=(c*dd-b*ee)/den;v=(a*ee-b*dd)/den
        hits+=int(((u>1e-6)&(v>1e-6)&(u+v<1-1e-6)).sum())
    return hits

def raster(parts,project,W,H,shade=None):
    """z-buffer; project(xyz)->(x,y,depth). Returns id buffer (index into parts) and an image when shade is given."""
    zb=np.full((H,W),1e9);idb=np.full((H,W),-1,'i4')
    img=np.full((H,W,3),24,np.uint8) if shade else None
    for k,s in enumerate(parts):
        t=s.xyz
        x,y,z=project(t)
        ok=np.isfinite(x).all(1)&(x.max(1)>0)&(x.min(1)<W)&(y.max(1)>0)&(y.min(1)<H)
        sel=np.flatnonzero(ok)
        if shade:
            fn=np.cross(t[sel,1]-t[sel,0],t[sel,2]-t[sel,0]);fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12)
        for a,j in enumerate(sel):
            X=x[j];Yy=y[j];Z=z[j]
            x0,x1=max(0,int(X.min())),min(W-1,int(X.max())+1);y0,y1=max(0,int(Yy.min())),min(H-1,int(Yy.max())+1)
            if x1<x0 or y1<y0:continue
            gx,gy=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
            d=(Yy[1]-Yy[2])*(X[0]-X[2])+(X[2]-X[1])*(Yy[0]-Yy[2])
            if abs(d)<1e-12:continue
            aa=((Yy[1]-Yy[2])*(gx-X[2])+(X[2]-X[1])*(gy-Yy[2]))/d;bb=((Yy[2]-Yy[0])*(gx-X[2])+(X[0]-X[2])*(gy-Yy[2]))/d;cc=1-aa-bb
            hit=(aa>=0)&(bb>=0)&(cc>=0);zz=aa*Z[0]+bb*Z[1]+cc*Z[2]
            sub=zb[y0:y1+1,x0:x1+1];win=hit&(zz<sub);sub[win]=zz[win];idb[y0:y1+1,x0:x1+1][win]=k
            if shade:img[y0:y1+1,x0:x1+1][win]=shade(s,j,fn[a])
    return idb,img

def seat(eye,yaw,pitch,W=1600):
    a,b=np.radians([yaw,pitch]);H=W*9//16
    f=np.array([np.cos(a),np.sin(a),0.]);r=np.array([-np.sin(a),np.cos(a),0.]);u=np.array([0,0,1.])
    R=np.stack([r,u*np.cos(b)-f*np.sin(b),f*np.cos(b)+u*np.sin(b)]);k=(W/2)/np.tan(np.radians(48.))
    def project(t):
        q=(t-eye)@R.T
        z=q[:,:,2];bad=(z<=4.).any(1)
        z=np.where(z>4.,z,np.nan)
        x=W/2+k*q[:,:,0]/z;y=H/2-k*q[:,:,1]/z
        x[bad]=np.nan
        return x,y,-1./z          # linear on screen, grows with distance
    return project,W,H

def local(parts):
    """Only what can stand between the pilot and the windscreen."""
    out=[]
    for s in parts:
        t=s.xyz;m=(t[:,:,0].max(1)>735)&(t[:,:,0].min(1)<1000)&(t[:,:,2].max(1)>95)&(t[:,:,2].min(1)<300)
        if m.any():
            from dataclasses import replace
            out.append(replace(s,idx=s.idx[m],mat=s.mat[m],n=s.n[m]))
    return out

def picture(path,sets):
    from PIL import Image,ImageDraw
    lut={}
    for key,h,r,mm,words in groups:
        for w in [key]+words.split():lut[w]=np.array([int(h[i:i+2],16) for i in (0,2,4)],float)
    tiles=[]
    for label,parts,side,win,rev,grey,marks in sets:
        (u0,u1,v0,v1),res=win
        V=np.array([D,Y*side,N*(-1 if rev else 1)])
        W=int((v1-v0)/res);H=int((u1-u0)/res)
        L=np.array([.25,.35*side,.9]);L/=np.linalg.norm(L)
        def project(t,V=V):
            q=(t-T)@V.T
            z=-q[:,:,2]
            if rev:
                x=np.where((q[:,:,2].max(1)<45)[:,None],(q[:,:,1]-v0)/res,np.nan)
            else:x=(q[:,:,1]-v0)/res
            return x,(q[:,:,0]-u0)/res,z
        def shade(s,j,nrm):
            new=s.name in NEW
            col=(np.array([210,165,90.]) if new else np.array([150,150,150.])) if grey else lut.get(s.slots[s.mat[j]],np.array([200,0,200.]))
            if s.name[-5:] in GLASS:col=np.array([40,60,75.])
            return np.clip(col*(.4+.6*abs(float(nrm@L))),0,255).astype(np.uint8)
        _,img=raster(parts,project,W,H,shade)
        tile=Image.fromarray(img);dr=ImageDraw.Draw(tile)
        dr.rectangle((0,0,W-1,20),fill=(12,12,12));dr.text((6,4),label,fill=(240,240,240))
        for kk,(uu,vv) in enumerate(marks):
            px=(vv-v0)/res;py=(uu-u0)/res
            dr.ellipse((px-40,py-40,px+40,py+40),outline=(255,140,0),width=3)
            dr.rectangle((px+30,py-52,px+52,py-30),fill=(255,140,0));dr.text((px+37,py-48),str(kk+1),fill=(0,0,0))
        tiles.append(tile)
    w=max(t.width for t in tiles);cols=2
    sheet=Image.new('RGB',(cols*(w+4),sum(max(a.height,b.height)+4 for a,b in zip(tiles[::2],tiles[1::2]))),(0,0,0));y=0
    for a,b in zip(tiles[::2],tiles[1::2]):
        sheet.paste(a,(0,y));sheet.paste(b,(w+4,y));y+=max(a.height,b.height)+4
    sheet.save(path)

def main():
    from liner_seat import seat as install
    F=foundation();X0=fixed(F);S0=still()
    S,rebate=install(S0)
    # The main project may already call glaze(); judge against the originals only.
    X=[s for s in X0 if s.name not in NEW]
    post0=next(s for s in S if s.name==P.POST)
    stale=len(post0.idx)!=1931
    h=(digest(F),digest(X),digest(S))
    F2,X2,untrimmed=P.glaze(F,X,S0)
    S2=[q if q.name!=P.LOWER else next(j for j in S if j.name==P.LOWER)for q in untrimmed]
    fail=[];out={'liner':rebate}
    a=next(s for s in S if s.name==P.LOWER)
    a0=next(s for s in S0 if s.name==a.name)
    t=a.xyz[np.any((a.p!=a0.p)[a.idx],(1,2))]
    clip=a0.xyz[[(a0.xyz.round(6)==row).all((1,2)).nonzero()[0][0]for row in rebate['trim']]]
    assert len(clip)==12 and len(t)==rebate['triangles']
    assert np.array_equal(np.delete(a0.idx,[np.where((a0.xyz==row).all((1,2)))[0][0] for row in clip],0),a.idx)
    for o in S2+F2+X2:
        if o.name==a.name:continue
        hit=near(o.xyz,t.min((0,1)),t.max((0,1)),1.)
        if len(hit) and (crossing(t,hit)or crossing(hit,t)):fail.append('new backing crosses '+o.name)
    def need(ok,text):
        if not ok:fail.append(text)
    need(not stale,'still() no longer carries the original straps (%d faces in %s)'%(len(post0.idx),P.POST))
    need(h==(digest(F),digest(X),digest(S)),'inputs changed')
    need(F2 is not F and X2 is not X and S2 is not S and all(a is b for a,b in zip(F,F2)),'lists')
    need([s.name for s in X2]==[s.name for s in X]+list(NEW) and all(a is b for a,b in zip(X,X2)),'fixed order')
    need([s.name for s in S2]==[s.name for s in S] and all(a is b for a,b in zip(S,S2) if a.name!=P.POST),'still order')
    post=next(s for s in S if s.name==P.POST);post2=next(s for s in S2 if s.name==P.POST)
    allowed=set(sl for s in F+X+S for sl in s.slots)
    out['removed_old_faces']={}
    for side,tag in ((1,'starboard'),(-1,'port')):
        m=P.strap(post,side);q=post.xyz[m]
        sl=np.array(post.slots,dtype=object)[post.mat[m]]
        out['removed_old_faces'][tag]=dict(part=P.POST,faces=int(m.sum()),slots={k:int((sl==k).sum()) for k in set(sl)},
            bounds=[np.round(q.min((0,1)),1).tolist(),np.round(q.max((0,1)),1).tolist()],first_face_indices=np.flatnonzero(m)[:6].tolist())
    need(len(post2.idx)==len(post.idx)-sum(v['faces'] for v in out['removed_old_faces'].values()) and np.array_equal(post2.p,post.p) and post2.slots==post.slots,'post edit')
    every=F+X+S2
    glass=np.concatenate([s.xyz for s in S if s.name[-5:] in GLASS])
    for s in X2[len(X):]:
        need(isinstance(s,Skin) and not np.any(s.pivot) and set(s.slots)<=allowed and s.n.shape==(len(s.idx),3,3),s.name+' type, pivot, slots')
        side=-1. if s.name.endswith('_L') else 1.
        fp=(s.xyz*.01).astype('<f4')*100
        legal=(np.abs(fp-np.roll(fp,1,axis=1)).max(axis=2).min(axis=1)>2.01e-5)
        need(legal.all(),s.name+' has an edge below UE import precision')
        r=dict(mesh=closed(s),bounds=[np.round(s.p.min(0),1).tolist(),np.round(s.p.max(0),1).tolist()],
            slots={k:int((np.array(s.slots,dtype=object)[s.mat]==k).sum()) for k in s.slots})
        need(r['mesh']['edges_used_oddly']==0,s.name+' not closed')
        pts=samples(s.xyz);lo,hi=s.p.min(0),s.p.max(0);clear={};worst=(np.inf,'')
        for o in every:
            t=near(o.xyz,lo,hi,8.)
            if not len(t):continue
            d=float(distance(pts,t).min())
            x1=crossing(s.xyz,t);x2=crossing(near(o.xyz,lo,hi,1.),s.xyz)
            need(x1==0 and x2==0,'%s crosses %s (%d,%d)'%(s.name,o.name,x1,x2))
            if d<3.:clear[o.name]=round(d,2)
            if d<worst[0]:worst=(d,o.name)
        r['clearance_cm']=clear
        m=P.survey(X,S,side)
        q=(s.p*[1,side,1]-T)@B.T
        off=np.abs(q[:,1]-m['centre'](q[:,0]))
        step=max(1,len(q)//1500)
        hg=np.array([a[2]-m['glass'](a[0],a[1]) for a in q[::step]])
        r['strap']=dict(width=round(m['width'],2),stations=[round(m['low'],2),round(m['high'],2)],brow_lip_chamfer=np.round(m['brow'],2).tolist(),
            lower_seal=np.round(m['seal'],2).tolist(),lower_frame_bevel=np.round(m['frame'],2).tolist())
        r['cap']=dict(stations=[round(float(q[:,0].min()),2),round(float(q[:,0].max()),2)],widest_half=round(float(off.max()),3),old_half=round(m['width']/2,3),
            height_over_glass=[round(float(hg.min()),3),round(float(hg.max()),3)])
        need(off.max()<=m['width']/2+.02,s.name+' wider than the strap')
        need(q[:,0].min()>=m['low'] and q[:,0].max()<=m['high'],s.name+' longer than the strap')
        dg=distance(pts,near(glass,lo,hi,4.));r['glass']=dict(nearest=round(float(dg.min()),3))
        need(.01<dg.min()<.2,s.name+' not seated on the glass')
        seals=samples(s.xyz[np.array(s.slots,dtype=object)[s.mat]=='toolGrip'],.3)
        bed=np.concatenate([near(o.xyz,lo,hi,2.) for o in S if o.name in (P.GLASS,P.LOWER,P.SEALS)])
        ds=distance(seals,bed);st=np.floor((seals-T)@D).astype(int)
        gap=np.array([ds[st==i].min() for i in np.unique(st)])
        r['seal_to_bed_gap_by_station']=dict(least=round(float(gap.min()),3),median=round(float(np.median(gap)),3),worst=round(float(gap.max()),3))
        need(gap.min()>.01 and gap.max()<.3,s.name+' seals not on their bed')
        need(crossing(s.xyz,near(glass,lo,hi,2.))==0 and crossing(near(glass,lo,hi,2.),s.xyz)==0,s.name+' enters the glass')
        for o,a_,b_ in (('GlazingLand',.1,.4),(P.SEALS,.02,.12),(P.LOWER,.02,.35),(P.POST,.1,.35)):
            need(a_<=clear.get(o,9)<=b_,'%s landing on %s is %s'%(s.name,o,clear.get(o)))
        out[s.name]=r
    # View from the flight deck: glass pixels, everything in the way drawn.
    isglass=lambda s:s.name[-5:] in GLASS
    L1=[s for s in local(F+X+S0) if not isglass(s)];L2=[s for s in local(F2+X2+S2) if not isglass(s)];LG=[s for s in local(S) if isglass(s)];views=[]
    for eye,name in ((EYE,'pilot eye'),(EYE+[0,-9,0],'9 cm to port'),(EYE+[0,9,0],'9 cm to starboard'),(EYE+[0,0,7],'7 cm up'),(EYE+[8,0,-5],'leaning in')):
        for yaw,pitch in ((0,0),(28,3),(-28,3)):
            pr,W,H=seat(eye,yaw,pitch)
            a,_=raster(L1,pr,W,H);b,_=raster(L2,pr,W,H);gl,_=raster(LG,pr,W,H)
            ga=(a<0)&(gl>=0);gb=(b<0)&(gl>=0)                 # glass with nothing solid before or behind it
            row=dict(eye=name,yaw=yaw,pitch=pitch,open_px_before=int(ga.sum()),open_px_after=int(gb.sum()),lost_px=int((ga&~gb).sum()),gained_px=int((gb&~ga).sum()))
            need(row['lost_px']==0,'view lost %s yaw %d: %d px'%(name,yaw,row['lost_px']))
            views.append(row)
    out['flight_deck_view_1600px']=views
    out['failed']=fail
    (ROOT/'check').mkdir(exist_ok=True)
    (ROOT/'check'/'cap-measure.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),'utf8')
    print('new obstruction',max(v['lost_px']for v in views),'in',len(views),'poses. failed:',fail,flush=True)
    return 1 if fail else 0
if __name__=='__main__':sys.exit(main())
