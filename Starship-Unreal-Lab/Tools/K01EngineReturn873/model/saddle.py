"""Finish the exposed backing between the aft service cover and each nozzle brow."""
import numpy as np
def finish(side,sources,io,divide,unit):
    key='part_02484';donor='part_02488' if side>0 else 'part_02487';leg='part_02479' if side>0 else 'part_02478'
    body,spec,uv=sources[key]
    paint=list(spec['slotAssets']).index('K01_Ivory')
    additions=io.Surface()
    # On the old atlas these overlapping support skins expose the edges of
    # light-blue triangles. Give the bare saddle its own continuous paint face
    # with the same finish as the purpose-made white brow.
    for k in (key,donor,leg):
        mesh,r,u=sources[k];slots=list(r['slotAssets']);out=io.Surface()
        for tri,slot in zip(mesh.faces,mesh.slots):
            if slots[slot]!='mat_0239' or max(tri[:,2])<239 or min(tri[:,0])>-738 or max(side*tri[:,1])<162:
                out.add(tri,slot);continue
            piece=tri
            for axis in (lambda p:-738-p[:,0],lambda p:side*p[:,1]-162,lambda p:p[:,2]-239):
                piece,rem=divide(piece,axis(piece))
                if rem is not None:out.add(rem,slot)
                if piece is None:break
            if piece is None:continue
            f=piece.copy()
            # Keep the original shared positions on the adjoining roof skin.
            f[:,6:8]=f[:,[0,1]]*.01;f[:,8:10]=f[:,6:8]*.25
            additions.add(f,paint)
        sources[k]=(out,r,u)
    b=sources[key][0]
    b.faces.extend(additions.faces);b.slots.extend(additions.slots)
    return len(additions.faces)
