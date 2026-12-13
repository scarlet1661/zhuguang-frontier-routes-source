"""Review the fitted lock from the floor, from the opposite gate and the gantry."""
from sun_print import geometry,eye,artwork
from PIL import Image
import sys,io,base64
from isolate import HERE
from orbit_verify import read,compile_dump,DUMP,cut
import numpy as np

def shop():
    body,_=geometry(['-'])
    body+='\n'+(HERE/'sliphouse.inl').read_text('utf8')
    return body
def proof():
    body=shop()
    layout="""
         for(int k:{-1,1}){
             Metal M; SlipHouse S(M,double(k),0);
             S.build();stock(M);
             Metal T; SlipHouse carriage(T,double(k),0);
             carriage.upperLine();stock(T);
         }"""
    views=[eye(-15,17,5.,6,-23,3.,73),eye(-18,-6,1.,-26,23,5.,74),
           eye(9.,2.,.6,0,23,1.65,76),eye(35,8,3,-3,-24,6,77)]
    im=artwork(views,body,layout,width=704,aa=2,star=(.142,.247,.877))
    rst=Image.new('RGB',(1408,792))
    for j,q in enumerate(im):rst.paste(q,(j%2*704,j//2*396))
    r=io.BytesIO();rst.save(r,'jpeg',quality=88)
    print(base64.b64encode(r.getvalue()).decode())
def checks():
    bake=shop()+DUMP+"""
    int main(){
        if(fopen_s(&outFile,"scan.bin","wb"))return 1;
        for(int route:{0,1,2})for(int k:{-1,1}){
            Metal M; SlipHouse S(M,double(k),route);
            S.build();emit(M);
            Metal T; SlipHouse trolley(T,double(k),route);trolley.upperLine();emit(T);
        }
        return fclose(outFile);
    }"""
    source=compile_dump(bake)
    file=io.BytesIO(source)
    for route in ['haven','relay','meadow']:
        for side in [-1,1]:
            a,b=read(file),read(file)
            assert np.isfinite(a).all() and np.isfinite(b).all()
            for t in (a,b):
                assert not cut(t,(-60,-15,-1.64),(60,15,16.)).any()
                if side>0:
                    assert not cut(t,(-2.61,0.,-1.64),(2.61,24.54,3.21)).any()
            # Swept body, excluding the upper race which contacts the rails.
            lo,hi=b.min((0,1)),b.max((0,1))
            assert not cut(a,(-42.,lo[1],lo[2]),(42.,hi[1],11.24-1.635)).any()
            print(route,side,len(a),len(b))
    assert file.tell()==len(source)
if __name__=='__main__':
    if '--check' in sys.argv: checks()
    else:proof()
