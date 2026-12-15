"""Curved join between the R34 headlining and the two K01 quarterlights.

Coordinates in ship cm. Only the two former stock angle cleats and the
internal return of the lining are carried into the revised pressing.
"""
import numpy as np
from presswork import smooth
from types import SimpleNamespace
from brow import components
from eye_sweep import model
POSTS=('SM_Stock_fitting_part_02241_bb2a4a5','SM_Stock_fitting_part_02242_d113612')
FINISH='M_Window_return_non_reflective_moulded_ef893cb'
# |y|, fore-aft relief, height adjustment. Measured at cross sections of
# the common sill and crown. The lower straight post stays on its jamb.
STATIONS=np.array([
    [0.,0.,0.],[43.,0.,0.],[78.,-1.2,0.],[112.,-4.5,-.4],
    [146.,-8.7,-1.4],[165.,-11.,-3.1],[180.,-13.5,-5.8],[194.,-15.1,-8.7],
    [202.,-16.,-5.8],[215.,-17.8,-1.55],[225.,-18.55,1.9],
    [235.,-19.9,6.85],[242.,-20.1,8.95],[247.,-19.25,8.34],
    [258.,-15.6,6.48],[269.,-12.14,3.77],[277.,-9.1,2.15],
    [283.,-6.7,.55],[288.,-4.,-.63],[292.,-1.45,-.9],[295.,0.,0.],[300.,0.,0.]])
def turn(p):
    q=p.astype('f8').copy()
    x,y,z=np.moveaxis(q,-1,0)
    side=np.abs(y)
    w=smooth((x-730.)/60.)*smooth((z-155.)/28.)
    dx=np.interp(side,*STATIONS[:,[0,1]].T)
    dz=np.interp(side,*STATIONS[:,[0,2]].T)
    x+=dx*w
    z+=dz*w
    return q

def lining(t):
    groups=components(SimpleNamespace(xyz=t,idx=range(len(t))))
    skins=groups[0]
    top=[k for k in groups if len(k)==76 and t[k,:,0].min()>789.6
         and np.abs(t[k,:,1]).min()>193.7 and np.abs(t[k,:,1]).max()>299.8]
    if len(skins)!=14784 or len(top)!=2:raise ValueError('R34 pressing changed')
    return skins,np.concatenate(top)

def sweep(data):
    """Resection long flanges before forming. Keep split normals and both UVs.
    Cutting by chord length globally gives the same joins on shared edges."""
    out=[]
    for original in data.astype('f8'):
        ring=original.copy()
        across=np.abs(ring[:,2])*100.
        first=np.floor(across.min()/3.)+1
        last=np.ceil(across.max()/3.)
        if across.max()-across.min()<2.9:last=first
        for j in range(int(first),int(last)):
            s=j*3.
            low=[];high=[]
            for a,b in zip(ring,np.roll(ring,-1,axis=0)):
                da=abs(a[2])*100.-s;db=abs(b[2])*100.-s
                if da<=0:low.append(a)
                if da>=0:high.append(a)
                if da*db<0:
                    c=a+(b-a)*(da/(da-db))
                    low.append(c);high.append(c)
            for i in range(2,len(low)):out.append([low[0],low[i-1],low[i]])
            ring=np.asarray(high)
        for i in range(2,len(ring)):out.append([ring[0],ring[i-1],ring[i]])
    out=np.asarray(out)
    # Surface covectors move with the same deformation as the sheet.
    pos=out[:,:,:3][:,:,[0,2,1]]*100.
    n=out[:,:,3:6][:,:,[0,2,1]]
    eps=.0001
    jac=np.stack([(turn(pos+d)-turn(pos-d))*(.5/eps)for d in eps*np.eye(3)],axis=2)
    if np.min(np.linalg.det(jac))<=.2:raise ValueError('fold crossed')
    normal=np.linalg.solve(jac,n[...,None])[...,0]
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    out[:,:,:3]=turn(pos)[:,:,[0,2,1]]*.01
    out[:,:,3:6]=normal[:,:,[0,2,1]]
    out=out.astype('<f4')
    delta=(out[:,:,:3]-np.roll(out[:,:,:3],1,axis=1))*100.
    if np.abs(delta).max(2).min()<=.00003:raise ValueError('split on a ring')
    return out

def import_posts(doc,array):
    out=[]
    for name in POSTS:
        node,=[q for q in doc['nodes']if q['name']==name]
        sub,=doc['meshes'][node['mesh']]['primitives']
        if doc['materials'][sub['material']]['name']!=FINISH:raise ValueError(name)
        a=sub['attributes']
        data=np.hstack([array(a[n]) for n in ('POSITION','NORMAL','TEXCOORD_0','TEXCOORD_1')])
        old=data[array(sub['indices']).reshape(-1,3)]
        tip=np.ptp(old[:,:,2],axis=1)>.5
        if old.shape!=(13,3,10) or tip.sum()!=1:raise ValueError('stock jamb')
        out.extend([old[~tip],sweep(old[tip])])
    return np.concatenate(out)

def formed():
    # Capture the arrays sent to native import, including the folded stock
    # triangles. No separate approximation or copy of the cabin in the stand.
    from windscreen_fit import append
    from lookout import File
    from rib_loft import Skin
    class Transfer(File):
        def mesh(self,name,prims):
            self.sheet=prims
            return super().mesh(name,prims)
    packet=Transfer([])
    plan={}
    record=append(packet,plan)
    result=[]
    for i,(mat,vertices,faces) in enumerate(packet.sheet):
        m=packet.g['materials'][mat]['name']
        hue=('toolLip' if m.startswith('M_Cabin_warm_') else
             'toolGrip' if m==FINISH else 'toolCast')
        p=vertices[:,[0,2,1]].astype('f8')*100.
        ids=faces.reshape(-1,3)
        keep=p[ids]
        ids=ids[(keep[:,:,0].max(1)>690)&(keep[:,:,2].max(1)>145)]
        if not len(ids):continue
        normals=vertices[:,[3,5,4]][ids]
        result.append(Skin('QWindow'+str(i),np.zeros(3),p,normals,ids[:,::-1],
                           np.zeros(len(ids),dtype=np.int32),[hue]))
    return result

def linkage(t,top,ref,T):
    """Remount two inner header catches on the new slope. Carry the short
    return links between pin centres, not by translating their ceiling ends."""
    cs=components(SimpleNamespace(xyz=t,idx=range(len(t))))
    hinges=[149,150,182,183,202,203,264,265,490,491,538,539,763,764,765,823,824,825]
    feet=np.concatenate([cs[i] for i in hinges])
    links=np.r_[cs[724],cs[725]]
    if len(feet)!=1304 or len(links)!=40:raise ValueError(('retainer catch changed',len(feet)))
    def fit(x):
        p=x.copy()
        p[...,0]=.625*(x[...,0]+5.15)+.78062475*(x[...,2]+2.148)-7.54
        p[...,2]=-.78062475*(x[...,0]+5.15)+.625*(x[...,2]+2.148)+5.71
        return p
    local=(t[feet]-T)@ref.T
    if local[...,0].min()<-7.8 or local[...,0].max()>-3.:raise ValueError('unexpected catch bounds')
    A=np.array([-13.55,0.,.53])
    B=np.array([-5.166,0.,.347])
    Q=(t[links]-T)@ref.T
    D=B-A;E=fit(B)-A
    cross=np.cross(D,[0.,1.,0.])
    along=(Q-A)@D/(D@D)
    offset=(Q-A)@cross/np.linalg.norm(cross)
    P=A+along[...,None]*E+offset[...,None]*np.cross(E,[0.,1.,0.])/np.linalg.norm(E)
    P[...,1]=Q[...,1]
    I=np.r_[feet,links]
    return I,np.concatenate([fit(local),P])@ref+T
