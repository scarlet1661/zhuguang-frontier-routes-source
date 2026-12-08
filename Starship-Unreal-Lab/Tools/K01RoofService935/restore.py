"""Restore the 932 nozzle-side skin and keep only the inboard handhold cut from 934."""
import numpy as np
from Exterior748.model import clip
def single_socket(base,ev,g):
 b,_,_=base(ev/'K01FlushLadder932/model');f=np.array(b.faces);p=f[:,:,:3];slots=np.array(b.slots)
 zone=(p[:,:,0].max(1)>=325.45)&(p[:,:,0].min(1)<=332.55)&(p[:,:,1].max(1)>=-312.7)&(p[:,:,1].min(1)<=-262.3)&(p[:,:,2].max(1)>=305)
 keep=g.io.Surface();keep.faces=list(f[~zone]);keep.slots=list(slots[~zone])
 outline=g.outline(325.45,332.55,-312.7,-262.3,2.8)
 for piece,slot in zip(f[zone],slots[zone]):
  v=piece.copy();v[:,[1,2]]=v[:,[2,1]]
  inner,rest=clip(v,outline,True)
  if inner is None or len(inner)<3 or inner[:,1].mean()<300:keep.add(piece,slot);continue
  for a in rest:
   a[:,[1,2]]=a[:,[2,1]];keep.add(a,slot)
 return keep
