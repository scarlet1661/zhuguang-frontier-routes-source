"""Terminate the two nose corners with a folded shoe and land the fairing below the sill."""
import numpy as np
from fairing import clip
def sill_land(mesh,parts,piv,site,side):
    # Take the existing hull pressing for the short apron. Its original roll
    # is only a fraction of a centimetre behind the accepted seal at this joint.
    for key in ['part_02460','part_02461','part_02462','part_02463','part_02464','part_02465']:
        raw=parts[key];idx=site.fbx.triangles(raw)
        xyz=raw['V']*[100,-100,100]+piv[key]
        tt=xyz[raw['corners'][idx]]
        dark=np.array(raw['slots'])[np.repeat(raw['mat'],raw['sizes']-2)]=='mat_0237'
        near=(tt[:,:,0].min(1)<935)&(tt[:,:,0].max(1)>849)&(tt[:,:,2].min(1)<106)&(tt[:,:,2].max(1)>68)&((side*tt[:,:,1]).max(1)>260)
        for q in tt[near&dark]:
            for ax,c,sg in [(0,849,1),(0,935,-1),(2,68,1),(2,106,-1),(1,side*254,side)]:
                q=clip(q,ax,c,sg)
                if len(q)<3:break
            if len(q)<3:continue
            q[:,1]+=side*.105
            for j in range(1,len(q)-1):mesh.facet([q[0],q[j],q[j+1]],0)

def shoe(mesh):
    sg=mesh.side
    # Arc-length breakpoints follow the existing side flank, clipped chine and
    # front bulkhead. The light insert spans the turn, so the same part reads
    # from broadside and from ahead.
    wall=np.array([[1049.,165.5],[1054.,161.4],[1060.,155.8],[1065.3,150.2],
                   [1067.8,142.3],[1067.8,134.],[1067.8,126.]])
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(wall,axis=0),axis=1))]
    tangent=np.gradient(wall,arc,axis=0);tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    normals=np.stack((-tangent[:,1],tangent[:,0]),axis=1)
    def ring(t,a,b,zlo,zhi,offset):
        ss=a+t*(b-a)
        n=np.array([np.interp(ss,arc,normals[:,k]) for k in range(2)])
        n=n/np.linalg.norm(n)
        xy=np.array([np.interp(ss,arc,wall[:,k]) for k in range(2)])+offset*n
        bevel=max(0,1-min(ss-a,b-ss)/4.2)
        return [np.array([xy[0],sg*xy[1],zlo+4*bevel]),np.array([xy[0],sg*xy[1],zhi-4*bevel])]
    tx=np.unique(np.r_[0.,.025,.075,.15,.26,.37,.48,.56,.64,.75,.87,.925,.975,1.])
    levels=[(0,arc[-1],-12,32,-1.8,3),(.45,arc[-1]-.45,-12,32,2.4,3),
            (2.4,arc[-1]-2.4,-10,30,4.3,3),(4.2,arc[-1]-4.2,-8.7,28.7,4.3,1),
            (5.6,arc[-1]-5.6,-7.3,27.3,6.2,4),(8.,arc[-1]-8.,-5.5,25.5,7.2,4)]
    last=None
    for a,b,lo,hi,h,slot in levels:
        rows=[ring(t,a,b,lo,hi,h) for t in tx]
        if last:
            for i in range(len(rows)-1):
                for k in [0,1]:
                    quad=[last[i][k],rows[i][k],rows[i+1][k],last[i+1][k]]
                    mesh.facet(quad[:3],slot);mesh.facet([quad[0],quad[2],quad[3]],slot)
            for end in [0,-1]:
                q=[last[end][0],last[end][1],rows[end][1],rows[end][0]]
                mesh.facet(q[:3],slot);mesh.facet([q[0],q[2],q[3]],slot)
        last=rows
    for l,r in zip(last,last[1:]):
        mesh.facet([l[0],r[0],r[1]],6);mesh.facet([l[0],r[1],l[1]],6)

