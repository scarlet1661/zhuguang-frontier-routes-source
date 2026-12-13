"""Clip the real emitted triangles against the surveyed free volumes.
Dimensions in metres. No fake player sweep; software cuboids do not prove
an engine will respect the contact surfaces during flight.
"""
from orbit_verify import HERE,OUT,compile_dump,read,cut,DUMP,extent,store,digest,measure
import io
import sys
import numpy as np


def extract():
    parts=('orbital_pier.inl','pressure_leaf.inl','dock_jacket.inl','quay_keel.inl',
           'loading_walk.inl','transfer_arc.inl')
    sections=[(HERE/k).read_text('utf8') for k in parts]
    sections[0]=sections[0].split('// This room is a protected volume')[0]+'};'
    body='\n'.join(sections)
    raw=io.BytesIO(compile_dump(body+DUMP+"""
int main(){
    if (fopen_s(&outFile,"scan.bin","wb")!=0)return 3;
    {Metal M;highBayMetal(M);emit(M);}
    {Metal M;TransferArc k(M);k.crest();emit(M);}
    return fclose(outFile);
}"""))
    hall=read(raw)
    arc=read(raw)
    assert len(raw.read())==0
    return hall,arc,{n:digest(HERE/n) for n in parts}


def certify():
    t,arc,h=extract()
    # Dimensions from the active hangar, not the light shell parked behind it.
    # The sidewall ends at z17.9. The two sloping segments meet the roof
    # at y=+/-18.,z=22.; reduce their planes to axis-aligned tests by shearing.
    test={}
    def clip(n,f,a,b):
        mask=cut(f,a,b)
        test[n]={'hits':int(mask.sum()),'bounds':extent(f[mask])}
    clip('clear',t,[-71.,-14.,-1.63],[93.,14.,14.30])
    clip('wall',t,[-48.,-24.,-1.63],[48.,24.,17.90])
    clip('ceiling',t,[-48.,-18.,17.89],[48.,18.,23.09])
    clip('shop',t,[-3.31,23.5,-2.236],[3.31,30.81,4.975])
    clip('rearDoor',t,[-51.,-30.,-1.7],[-47.1,30.,14.4])
    clip('frontDoor',t,[47.1,-30.,-1.7],[51.,30.,14.4])
    for i in [1,-1]:
        p=t.copy()
        p[:,:,1]*=i
        p[:,:,2]+=p[:,:,1]*4.1/6.
        clip('shoulder'+str(i),p,[-48.,18.,17.89+12.30],[48.,24.,22.+12.30])
    clip('arcBack',arc,[-480.,-26.,-10.],[-48.,26.,30.])
    r=measure(arc)
    legacy=measure(t)
    # Also publish the conservative rectangular envelopes, including occupied
    # corners above the pitched roof and the 6 mm lap under the bottom pan.
    ok=(all(not x['hits'] for x in test.values()) and
        all(not v[0] for v in r.values() if isinstance(v,list) and isinstance(v[0],int)) and
        not (r['degenerate'] or legacy['degenerate']))
    return dict(sources=h,actual=test,arc=r,full_box_including_unused_corners=legacy,
                dimensions='m',passed=ok)


if __name__=='__main__':
    data=certify()
    store(OUT/('quay-'+sys.argv[1]+'.json'),data)
    print('hall',data['full_box_including_unused_corners']['triangles'],
          'arc',data['arc']['triangles'],data['actual'])
    if not data['passed']:
        raise SystemExit(1)
