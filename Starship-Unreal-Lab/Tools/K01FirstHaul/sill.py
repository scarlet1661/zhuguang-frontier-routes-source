"""Sill to bow. Reuse CHINE-45's fastening stations and continuous cross-section.
The original 829 heel extended outboard beyond the new casting by 16 cm."""
from dataclasses import replace
import numpy as np
from brow import components
from presswork import unit,smooth

def die(table):
    rows,nose,slim=table
    if not slim:return table
    assert np.allclose(rows[:2,1],[165.,165.+10.*30./29.])
    # The finish and elastomer both end inside the pressure jamb. Move the
    # last flange inboard up the mounting chamfer, clear of the door runner.
    last=[[0.,135.2,371.8,44.1,10.7,0.,25.1,.832],
          [9.,143.5,377.8,46.8,10.8,0.,25.1,.94],
          [17.,153.8,381.4,49.4,10.5,0.,25.1,1.],
          [23.,169.9,384.8,60.5,10.1,0.,25.,1.]]
    return np.vstack([last,rows[2:]]),nose,slim

def reform(s):
    # Roll just the superseded outer surface down to the real support.
    target=[c for c in components(s) if len(c)==1234 and
            np.array_equal(np.bincount(s.mat[c]),[934,258,42])]
    if len(target)!=1:raise ValueError('Door sill changed')
    band=target[0]
    points=np.unique(s.idx[band])
    others=np.ones(len(s.mat),bool);others[band]=False
    if np.intersect1d(s.idx[others],points).size:raise ValueError('Shared pressure seam')
    xyz=s.p.copy();n=s.n.copy()
    x,y,z=xyz[points].T
    # The substrate is still a single continuous surface. Derivative keeps
    # the highlight continuous even where the skin runs out behind the casting.
    def scale(x):
        return .22+.78*smooth((x-169.)/66.)
    xyz[points,1]=358.+scale(x)*(y-358.)
    xx,yy,_=s.xyz[band,::-1,:].transpose(2,0,1)
    r=scale(xx);dx=(scale(xx+.01)-scale(xx-.01))/.02
    n[band,:,1]/=r
    n[band,:,0]-=n[band,:,1]*(yy-358.)*dx
    n[band]=unit(n[band])
    # The pinch-weld below this jamb used to be the exposed end of the
    # stainless skirt. It now returns inside the primed sill, and the enamel
    # follows the full corner instead of fading to a single black triangle.
    folds=[c for c in components(s) if len(c)==6434 and (s.mat[c]==5).sum()==30]
    if len(folds)!=1:raise ValueError("Pinch weld changed")
    q=folds[0]
    mat=s.mat.copy()
    joint=q[(s.mat[q]==5)&(s.center[q,0]>117.)]
    if len(joint)!=15 or not np.max(s.xyz[joint,:,2])<6.:raise ValueError("Weld limit")
    mat[joint]=0
    # 829 carried a pair of projecting bumper caps. The new wrap-around
    # rocker has its own cast shoes here. Keeping both exposes a steel
    # crescent through the black elastomer when seen from above the stairs.
    retired=[q for q in components(s) if len(q)==472 and
            np.allclose(np.bincount(s.mat[q],minlength=9),[0,80,0,160,80,0,152,0,0]) and
            s.xyz[q,:,0].min()>1055. and np.abs(s.xyz[q,:,1]).min()>130.]
    if len(retired)!=2 or sorted(np.sign(s.center[q,1].mean()) for q in retired)!=[-1,1]:
        raise ValueError("Unexpected 829 bumper cap")
    keep=np.ones(len(s.idx),bool)
    keep[np.concatenate(retired)]=False
    if set(mat[keep])!=set(mat):raise ValueError('working finish lost')
    return replace(s,p=xyz,idx=s.idx[keep],n=n[keep],mat=mat[keep])
