"""Sweep trolley, suspended bins and freight door over continuous travel distances."""
from slip_preview import shop
from assemble import patch
import apron_service
from orbit_verify import compile_dump,DUMP,cut,read
from isolate import HERE,OUT,store
import numpy as np,io
def measure():
    source=apron_service.forming(shop(),lambda name:(HERE/name).read_text('utf8'),patch)
    packet=compile_dump(source+DUMP+"""
    int main(){
        if(fopen_s(&outFile,"scan.bin","wb"))return 1;
        for(int j=0;j<3;j++)for(double s:{-1.,1.}){
            Metal Walls;SlipHouse main(Walls,s,j);main.build();emit(Walls);
            Metal Arm;SlipHouse carrier(Arm,s,j);carrier.upperLine();emit(Arm);
            Metal Leaf;SlipHouse lift(Leaf,s,j);lift.shutter();emit(Leaf);
        }
        return fclose(outFile);
    }""",True)
    stream=io.BytesIO(packet);result=[]
    for route in ('haven','relay','meadow'):
        for hand in (-1,1):
            fixed,arm,leaf=read(stream),read(stream),read(stream)
            for t in (fixed,arm,leaf):
                assert np.isfinite(t).all()
                assert not cut(t,(-60,-15,-1.64),(60,15,16)).any()
            if hand>0:
                assert not cut(fixed,(-2.61,0.,-1.64),(2.61,24.54,3.21)).any()
                assert not cut(arm,(-2.61,0.,-1.64),(2.61,24.54,3.21)).any()
                lo=leaf.min((0,1));hi=leaf.max((0,1))+[0,0,5.50]
                assert lo[1]>24.19 and hi[1]<24.30 and hi[0]<2.6 and lo[0]>-2.6
                assert not cut(fixed,lo,hi).any()
            # Two contiguous vertical slices of the full swept volume. Clip
            # exactly at the plane through the interface. The rail itself
            # touches the bogies above 11.24 m by construction.
            w=arm.copy()
            w[:,:,1]*=hand
            fixed[:,:,1]*=hand
            seams=(w[:,:,2].min()-.001,8.09-1.635,11.24-1.635)
            hits=[]
            for dz,ez in zip(seams,seams[1:]):
                near=w[(w[:,:,2].max(1)>=dz)&(w[:,:,2].min(1)<=ez)]
                y0,y1=near[:,:,1].min(),near[:,:,1].max()
                extend=39.89+abs(near[:,:,0]).max()
                mask=cut(fixed,(-extend,y0,dz),(extend,y1,ez))
                hits.append(int(mask.sum()))
                if hits[-1]: print(route,hand,round(dz,3),round(ez,3),round(y1,3),hits[-1],np.round(fixed[mask][:2].mean(1),3))
            result.append(dict(route=route,flank=hand,hits=hits))
    assert stream.tell()==len(packet)
    assert not any(any(r['hits']) for r in result)
    store(OUT/'yard-sweeps-99.json',result)
    print(result)
if __name__=='__main__':measure()
