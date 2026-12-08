"""Two removable compression latches. Ship-local centimetres, fitted to the installed hatch and shoulder."""
import math
import numpy as np
from berth_panels653 import out,surfaces,write,read,L
from passage650 import axis_hits

def main():
    tri,ids,_,_=surfaces()
    parts=['part_02487','part_02491']
    mask=np.isin(ids,parts);tri,ids=tri[mask],ids[mask]
    verts=[];faces=[];slots=[];contacts=[]
    def skin(x,z,part):
        return min(v for tag,v in axis_hits(tri,ids,[x,-800,z],1) if tag==part)
    def shell(rings,slot):
        # Rings follow the profile section. Orient each triangle towards the exterior.
        start=len(verts); section=len(rings[0]);pts=np.array(rings).reshape(-1,3);verts.extend(pts)
        centre=pts.mean(0)
        polygons=[list(range(section)),list(range(len(pts)-section,len(pts)))]
        for row in range(len(rings)-1):
            for k in range(section):
                a=row*section+k;b=row*section+(k+1)%section;polygons.append([a,b,b+section,a+section])
        for poly in polygons:
            for k in range(1,len(poly)-1):
                f=[poly[0],poly[k],poly[k+1]];a,b,c=pts[f]
                if np.dot(np.cross(b-a,c-a),a-centre)<0:f.reverse()
                faces.append([start+i for i in f]);slots.append(slot)
    for x in (-715,-485):
        def rail(dx,width,levels,slot):
            rings=[]
            for z,inner,outer in levels:
                ring=[]
                for ox,offset in [(-width/2,inner),(width/2,inner),(width/2,outer),(-width/2,outer)]:
                    xx=x+dx+ox
                    ring.append([xx,skin(xx,z,parts[0])-offset,z])
                rings.append(ring)
            shell(rings,slot)
        # Fixed base on the shoulder, hinges either side of the lever, keeper seated on the hatch.
        rail(0,22,[(26,-.15,1.7),(29,-.15,3.2),(39,-.15,3.2),(41,-.15,1.7)],0)
        for dx in (-7.8,7.8):rail(dx,3.8,[(30,2,5),(35,2,9),(40,2,9),(43,2,5)],0)
        ring=[]
        for z in (55,64):
            r=[]
            for dx,depth in [(-9,-.15),(9,-.15),(9,5.1),(-9,5.1)]:
                xx=x+dx;r.append([xx,skin(xx,z,parts[1])-depth,z])
            ring.append(r)
        shell(ring,0)
        rail(0,11,[(34,5,8),(38,5,11),(48,8,12),(59,6,9.8),(62,5.5,8)],1)
        rings=[]
        for dx in (-10.5,10.5):
            xx=x+dx
            rings.append([[xx,skin(xx,38,parts[0])-6.8+1.7*math.cos(a),38+1.7*math.sin(a)] for a in np.arange(8)*math.pi/4])
        shell(rings,1)
        contacts.append(dict(xCm=x,baseShoulderY=skin(x,33,parts[0]),keeperHatchY=skin(x,60,parts[1]),seatOverlapCm=.15))
    verts=np.array(verts);manifest=read(L/'SourceData/import-manifest.json')['parts']
    pivot=np.array(next(p['origin'] for p in manifest if p['id']==parts[1]))
    assert verts[:,2].max()<65 and np.all(np.isfinite(verts))
    write(out/'latches-mesh.json',dict(testOnly=True,installed=False,units='metres relative to hatch pivot',
        points=((verts-pivot)/100).round(7).tolist(),faces=faces,slots=slots,contacts=contacts,
        materials=['/Game/Wayfarer/Materials/Instances/MI_mat_0237','/Game/Wayfarer/Materials/Instances/MI_mat_0238'],
        pivotShipCm=pivot.tolist(),asset='/Game/Inspection653/SM_K01_PortHatch_Latches',parent=parts[1]))

if __name__=='__main__':main()
