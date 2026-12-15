"""Read K-01's production delivery case and deck binding. No independent prop models."""
import re,json
import numpy as np
from freight_press import geometry
from freight_finish import COLORS

def cartons(g,lab,sel,pbr,room):
    skin=[]
    for i,(rgb,r,m) in enumerate(COLORS):
        c=np.frombuffer(bytes.fromhex(rgb),dtype='uint8')/255
        skin.append(g.add('materials',pbr('freight_'+str(i),np.where(c>.04045,((c+.055)/1.055)**2.4,c/12.92),r,m)))
    # The source generator emits convex rings. Triangulate from the loop
    # and append flat normals per face, swapping handedness only once.
    def mesh(key,groups):
        prim=[]
        for tile,arr in sorted(groups.items()):
            q=np.array(arr,dtype='f').reshape(-1,3,3)
            n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
            m=np.linalg.norm(n,axis=1)
            q=q[m>1e-7]
            n=n[m>1e-7]/m[m>1e-7,None]
            a=np.hstack((q.reshape(-1,3),np.repeat(n,3,0)))[:,[1,2,0,4,5,3]]*np.array([.01,.01,-.01,1.,1.,-1.])
            prim.append((skin[tile],a,np.arange(len(a)).reshape(-1,3)[:,[0,2,1]].ravel()))
        return g.mesh(key,prim)
    verts,faces,slots,_,_=geometry(False)
    groups={}
    for f,t in zip(faces,slots):
        groups.setdefault(t,[]).extend((verts[f[0]],verts[f[j]],verts[f[j+1]]) for j in range(1,len(f)-1))
    case=mesh('S1',groups)
    models=json.loads((lab/'SourceData/runtime-cargo-bindings.json').read_text('utf8'))['models']
    deck=[(m['boundsMin'],m['boundsMax']) for m in models if m['id'] in ('cpart_00002','cpart_00003','cpart_00004','cpart_00005')]
    assert len(deck)==4
    paint=(sel/'WayfarerCargoPresentation.cpp').read_text('utf-8-sig')
    p={k:float(v) for k,v in re.findall(r'constexpr double (\w+)=([.0-9]+);',paint)}
    pack=(sel/'WayfarerCargo.cpp').read_text('utf-8-sig')
    pattern=r'Case.Position=FVector3f\(Large\?0:\(Col-.5\)\*([\d.]+),([\d.]+)\+Level\*([\d.]+),-\(Row-.5\)\*([\d.]+)\);'
    dy,z0,dz,dx=(100*float(f) for f in re.search(pattern,pack).groups())
    assert 'Col=J%2,Level=SingleLayer?0:(J/2)%2,Row=SingleLayer?J/2:J/4;' in pack
    for a,units in enumerate([8,4]):
        name='consignment'+str(a)
        anchor=g.attach(name,room)
        groups={}
        def slab(tile,lo,hi):
            assert all(b>a for a,b in zip(lo,hi))
            for i in range(3):
                u,v=(i+1)%3,(i+2)%3
                for s in (0,1):
                    poly=[]
                    for aa,bb in ((0,0),(1,0),(1,1),(0,1)):
                        c=[0,0,0];c[i]=(lo,hi)[s][i];c[u]=(lo,hi)[aa][u];c[v]=(lo,hi)[bb][v]
                        poly.append(c)
                    if not s:poly.reverse()
                    groups.setdefault(tile,[]).extend([[poly[0],poly[1],poly[2]],[poly[0],poly[2],poly[3]]])
        for lo,hi in deck:slab(3,lo,hi)
        for j in range(units):
            x=-(j//(2 if units==4 else 4)-.5)*dx;y=(j%2-.5)*dy
            z=z0+(j//2%2 if units==8 else 0)*dz
            g.attach(name+'_case'+str(j),anchor,case,[y*.01,z*.01,-x*.01])
            if z>z0:slab(5,(x-24,y-26,z-p['LayerGap']),(x+24,y+26,z))
        top=z0+(dz if units==8 else 0)+50
        base=p['DeckTop'];foot=base+p['RailHigh']
        slab(5,(-dx/2-24,-dy/2-26,base),(dx/2+24,dy/2+26,z0))
        def band(tile,l,r,v,w,z,h):
            slab(tile,(min(l,r),min(v,w),z),(max(l,r),max(v,w),h))
        for s in (-1,1):
            band(1,s*p['ChockInner'],s*p['DeckHalfX'],-p['DeckHalfY'],p['DeckHalfY'],base,base+p['ChockHigh'])
            band(4,-p['RailHalfX'],p['RailHalfX'],s*p['RailInnerY'],s*p['RailOuterY'],base,foot)
            for side in (-1,1):
                x=s*dx/2+side*p['BandOffset'];l=x-p['BandHalf'];r=x+p['BandHalf']
                h=top+p['BandTopGap'];dh=p['BandThick']
                band(9,l,r,-p['BandSpanY'],p['BandSpanY'],h,h+dh)
                for d in (-1,1):
                    outer=d*p['BandOuterY']
                    band(9,l,r,d*p['BandInnerY'],outer,foot,h+.5*dh)
                    band(3,x-p['FootHalf'],x+p['FootHalf'],outer,outer+d*p['FootThick'],foot,base+p['FootHigh'])
        g.attach(name+'_deck',anchor,mesh(name+'_deck',groups))
