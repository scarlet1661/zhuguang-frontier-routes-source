"""Lens-level and reverse proof for the two terminal outward vistas.
Runs the real construction code without generating Unreal content or editing a flight."""
import io,sys,base64
import numpy as np
from PIL import Image
from sun_print import unit,geometry,eye,artwork
from sailing_envelope import geometry_source
from orbit_verify import DUMP
VIEWS=dict(
    aim=eye(14,0,1.87,460,0,2.,79),
    slit=eye(12,0,1.87,480,0,8,45),
    wide=eye(109,0,2,460,0,-23,103),
    inR=eye(436,-101.,20,11.,-53.,1,100),
    inM=eye(442,75.,30.,10.,32.,-18,100),
    bay=eye(12.,0.,2.,170.,0.,-18.,96),
    side=eye(204.,-101.,17.,435.,104.,4.,68),
    anchor=eye(743.,-106.,187.,304.,95.,10.,73),
    dock=eye(141.,-37.,13.,0.,0.,-4.,73),
    close=eye(245,0.,2.,0.,0.,-27,96),
    spin=eye(90.,0.,1.,92.,-300.,-38.,96),
    east=eye(94.,0.,1.,110.,365.,-33.,96),
    long=eye(1133,-302.,57.,10.,0.,-25.,96),
    farm=eye(898,235.,94.,0.,0.,20.,76.),
    above=eye(498,-198,1748,5.,2.,1.,68),
    atlas=eye(1471,655,475,0.,0.,0.,73.),
    back=eye(-938.,-780.,-81.,40.,0.,8.,65),
    tower=eye(110.,-690.,101.,305.,0.,0.,71),
    crown=eye(760,280,420,185.,-72.,10.,60),
    garden=eye(761,211,58,334.,-110.,53.,65),
    section=eye(44.,162.,-306.,294.,-135.,15.,82.))
def scene(version,place,manual=False):
    body=geometry_source(version)
    body=body.split(DUMP,1)[0]
    if place=='relay':
        call='{Metal M;ObserverCity p(M);p.build();stock(M);}'+geometry(['freight'],True)[1].replace('stock(M);','stock(M);')
    elif place=='haven':
        call='{Metal M;Crown p(M);p.build();HighLine l(M);l.viaduct();stock(M);}'
    else:
        call='{Metal M;WFCultivationArc p(M);p.build();stock(M);}'
    return body,call
def proof(tag,port,points,sz=600,cols=2,aa=1):
    body,call=scene(tag,port)
    cells=artwork([VIEWS[k]for k in points],body,call,width=sz,aa=aa,star=(.359,.736,.574)if port=='haven' else ((.283,.568,.773)if port=='meadow' else (.690,.669,.276)))
    row=cells[0].height
    grid=Image.new('RGB',(sz*cols,row*((len(cells)+cols-1)//cols)))
    store=io.BytesIO()
    for i,im in enumerate(cells):grid.paste(im,(i%cols*sz,i//cols*row))
    grid.save(store,quality=92,format='JPEG')
    return store.getvalue()

if __name__=='__main__':
    print(base64.b64encode(proof(sys.argv[1],sys.argv[2],sys.argv[6:],*(int(a)for a in sys.argv[3:6]))).decode('ascii'))
