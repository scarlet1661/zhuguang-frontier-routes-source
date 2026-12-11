"""Fit both falls to an off-grain hang. Integrate the vertical correction on the yarn paths."""
import numpy as np
from mathutils import Vector

def ease(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)

def warp(obj,grid,edge):
    mesh=obj.data
    pos=np.array([tuple(obj.matrix_world@v.co) for v in mesh.vertices])
    x,y,z=pos.T
    u=(y-255.925)/18.355
    v=np.zeros(len(x))
    for lp in mesh.loops:v[lp.vertex_index]=mesh.uv_layers.active.data[lp.index].uv.y
    front=np.where(v<.57,1.,-1.)
    drop=91.-z
    free=ease((drop-1.0)/28.)
    hem=ease((drop-33.)/10.)
    def profile(u,drop):
        # The narrow creases under the hanger spread into fewer broad valleys.
        weight=ease(drop/5.5)*(1.-ease((drop-4.)/19.))
        g=u+.085*free-.021*np.sin(u*3.2)*free
        def bump(q,w):return np.exp(-np.square((g-q)/w))
        gathered=(.30*bump(-.695,.127)-.21*bump(-.47,.106)+.41*bump(.036,.13)
                 -.24*bump(.22,.09)+.24*bump(.67,.09))
        flutes=(1.21*bump(-.71,.185)-.46*bump(-.39,.23)+.57*bump(.054,.235)
                -.28*bump(.29,.133)+1.05*bump(.67,.196))
        return gathered*weight+flutes*ease(drop/19.)+.28*hem*(.9-u)
    dx=profile(u,drop)
    # Reduce projected width locally. Keep the two plies off each other at the folded band.
    shift=dx+front*.081*ease((drop-4.)/9.)
    dy=-.40*u*ease(drop/21.)-.19*u**3*free+.32*free
    dy+=.18*front*ease(drop/19.)*u
    # Hem faces out, just at the stitched return, rather than turning up the whole bottom.
    shift+=.12*ease((drop-42.15)/1.75)
    out=pos.copy()
    out[:,0]+=shift
    out[:,1]+=dy
    # Advance one fall at the expense of the other with a small slant across the rail.
    out[:,2]+=front*ease((drop-1.)/30.)*(.83*u+.33*np.exp(-((u+.71)/.18)**2)-.14)
    if not edge:
        r,c=grid['rows'],grid['columns']
        def mid(a):return a.reshape(2,r,c,3).mean(axis=0)
        def lengths(a):return np.linalg.norm(np.diff(mid(a),axis=0),axis=2).sum(axis=0)
        before=lengths(pos)
        # Integrate actual warp stretch from top to bottom on each side, leaving the contact arc untouched.
        correction=np.zeros((r,c))
        for sign in (-1,1):
            # Ply order follows grid topology even where the second fall rolls past x=27.
            crest=mid(pos)[:,0,2].argmax()
            indices=np.where((mid(pos)[:,0,2]<90.85)&((np.arange(r)-crest)*sign>0))[0][::sign]
            a,b=mid(pos)[indices],mid(out)[indices]
            length=np.linalg.norm(np.diff(a,axis=0),axis=2)
            dxy=np.diff(b[:,:,:2],axis=0)
            target=np.sqrt(np.maximum(.01*length**2,length**2-(dxy**2).sum(2)))
            correction[indices[1:]]=np.cumsum(-np.diff(a[:,:,2],axis=0)-target,axis=0)
        out[:,2]+=np.tile(correction.ravel(),2)
        after=lengths(out)
        change=float(np.abs(after-before).max())
        measured=dict(warpBeforeCm=float(before.mean()),warpAfterCm=float(after.mean()),maxLengthErrorCm=change)
        uv=v.reshape(2,r,c)[0]
        # Columns run along ship +Y, the opposite of Blender +Y. Match by
        # measured rail side and keep the two seam roots on their own skins.
        grid['edgeMap']=[(mid(pos)[0,i,1],uv[::-1,i],out.reshape(2,r,c,3)[:,::-1,i]) for i in (0,c-1)]
    else:
        # Use the same offsets interpolated on the original overlock arc length.
        maxGap=0.
        for mask in [u<0,u>0]:
            axis,st,skins=min(grid['edgeMap'],key=lambda g:abs(g[0]-y[mask].mean()))
            assert (np.diff(st)>0).all() and abs(axis-y[mask].mean())<.35
            positions=pos[mask].reshape(-1,6,3)
            stations=v[mask][::6]
            tips=np.stack([np.column_stack([np.interp(stations,st,xyz) for xyz in skin.T]) for skin in skins],axis=1)
            result=positions+(tips.mean(1)-positions[:,[0,5]].mean(1))[:,None]
            result[:,0]=tips[:,0]
            result[:,5]=tips[:,1]
            out[mask]=result.reshape(-1,3)
            maxGap=max(maxGap,float(np.linalg.norm(result[:,[0,5]]-tips,axis=2).max()))
        measured={'seamAnchorErrorCm':maxGap}
    inverse=obj.matrix_world.inverted()
    for q,p in zip(mesh.vertices,out):q.co=inverse@Vector(p)
    mesh.update()
    return dict(**measured,hemReliefCm=float(np.ptp(out[z<47.25,2])),maxXShiftCm=float(np.max(np.abs(out[:,0]-x))),frontCornersCm=out[z<47.2,2].min().item())
