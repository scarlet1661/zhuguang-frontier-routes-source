"""Read back real launch attitudes. Render the original full metre meshes with a
single offline key and short ray-traced contacts. No film, game or asset IO.
Camera uses both the recorded heading and the planet vector, retaining ship roll.
"""
from pathlib import Path
import numpy as np
from PIL import Image
from isolate import OUT,HERE,load
from orbit_verify import compile_dump
import math,sys

def unit(x):
    n=np.linalg.norm(x)
    assert n>1.e-8
    return np.array(x)/n

def orth(x,y):
    a=unit(x)
    c=unit(np.cross(x,y))
    return np.array([a,np.cross(c,a),c]).T

def view(s):
    scene=s['scene']
    assert scene['valid'] and scene['basis']=='haven'
    # From berth basis into world coordinates at the actual launch site.
    f=unit(scene['attitude'])
    p=np.array(scene['inBay'])*.01
    to_planet=np.array([-7500000.,0.,-1200000.])-p
    rows=orth(f,to_planet)@orth(np.array([1.,0.,0.]),np.array(scene['agri_world'])).T
    return p+rows@(.01*np.array(scene['eye'])),rows[:,0],rows[:,1],80.

def eye(x,y,z,tx,ty,tz,fov=65):
    pos=np.array([x,y,z],dtype=float)
    forward=unit([tx-x,ty-y,tz-z])
    return pos,forward,unit(np.cross([0,0,1],forward)),float(fov)

def artwork(named,body,calls,width=608,aa=1,star=(.359,.736,.574),ink=False):
    lights=unit(star)
    head="""#include <vector>
#include <thread>
#include <algorithm>
#include <atomic>
#include <memory>
#include <numeric>
struct Triangle {V3 a,b,c;};
static std::vector<Triangle> tris;
"""
    ray_file=(HERE/'ao_bvh.h').read_text('utf8').split('struct Emitter')[0]
    src=body+'\n'+head+ray_file+(HERE/'sun_print.inl').read_text('utf8')+'\n'
    if ink:
        src=src.replace('if(i<0)return Vec(.002f,.004f,.009f);','if(i<0)return Vec(0.f,0.f,0.f);')
    def vector(v):
        return 'Vec('+','.join('%.8ff'%n for n in v)+')'
    src+='int main(){FILE* out;if(fopen_s(&out,"scan.bin","wb"))return 9;'+calls+'\nprepare();'
    for pos,forward,right,hfov in named:
        src+='shoot(out,'+','.join(map(vector,(pos,forward,right,lights)))+',%.10ff,%d,%d);\n'%(math.tan(math.radians(hfov*.5)),width,aa)
    src+='return fclose(out);}'
    buf=compile_dump(src,optimize=True)
    rgb=np.frombuffer(buf,dtype='u1').reshape((len(named),width*9//16,width,3))
    return [Image.fromarray(a) for a in rgb]

def geometry(files,fresh=True):
    box=(HERE/'orbital_pier.inl').read_text('utf8')
    text=box[:box.index('// This room is a protected volume')]+'};\n'
    calls='' if fresh else '{Metal M;DawnPort p(M);p.build();stock(M);}'
    text+=(HERE/'dawn_habitat.inl').read_text('utf8')
    for arg in files:
        if arg=='-':continue
        if arg=='hall':
            text+=(HERE/'dock_jacket.inl').read_text('utf8')+'\n'
            calls+='{Metal M;DockJacket j(M);j.hall();stock(M);}'
        elif arg=='freight':
            from tower_build import extension
            from quayhead import revise
            text+=revise('freight',extension((HERE/'spur.inl').read_text('utf8')))+'\n'
            calls+="""
            {Metal M;ShipmentArm j(M);j.build();
            const double QuayEuler[]={5.15,-13.7,-6.5};
            V3 x,y,z,u(1.,0.,0.),v(0.,1.,0.),w(0.,0.,1.);
            double a=QuayEuler[0]*UE_PI/180.,b=QuayEuler[1]*UE_PI/180.,c=QuayEuler[2]*UE_PI/180.;
            x=(u*cos(b)+v*sin(b))*cos(a)+w*sin(a);
            y=(u*cos(b)+v*sin(b))*(sin(a)*sin(c))+(v*cos(b)-u*sin(b))*cos(c)-w*sin(c)*cos(a);
            z=x^y;
            V3 foot(14.e2,-122.e2,2.e2);
            for(int i=0;i<Count;i++)for(int k=0;k<M.Sections[i].Vertex.Num();k++){
                V3 rel=M.Sections[i].Vertex[k]-foot;M.Sections[i].Vertex[k]=foot+x*rel.X+y*rel.Y+z*rel.Z;
            }
            stock(M);}
            """
        elif arg=='drydock':
            import hashlib
            standalone=(HERE.parents[2]/'Starship-Interior/artifacts/gameplay-art'/
                        'ART-SHIP-K01-interior-detail-v1/candidate-firsthaul-dawn-11/dawn.inl')
            unit_data=standalone.read_bytes()
            if hashlib.sha256(unit_data).hexdigest()!='060fc05edc8db4847c338fd920442b49bae30d10d18d4664006268edaefd6ddf':
                raise ValueError('DAWN-11 source has changed')
            text+='\n'+unit_data.decode('utf8')+'\n'
            calls+='{Metal M;dawnDrydock(M);stock(M);}'
        else:
            file,cls=arg.split(':')
            assert file.isidentifier() and cls.isidentifier()
            from quayhead import revise
            text+='\n'+revise(file,(HERE/(file+'.inl')).read_text('utf8'))
            if cls!='inc':calls+='{Metal M;'+cls+' a(M);a.build();stock(M);}'
    return text,calls

def main(args):
    import base64,io
    q=OUT/'tests/prologue92'
    samples=load(q/'samples.json')
    r=load(q/'order.json')
    setups={
       'dusk':eye(1044,-730,451,-135,0.,24.,53.),
       'night':eye(-944,611,-384,-149,0.,24.,67.),
       'wide':eye(1284,-802,483,-180,0.,73.,70.),
       'aft':eye(-1224,885,285,-133,0.,67.,70.),
       'plan':eye(689,340,1290,-153,0.,67.,66.),
       'rise':eye(521,737,742,-150,0.,25.,61.),
       'rail':eye(230,-316,50,-67,-61,28.,83.),
       'starboard':eye(208,40,39,14,77,28,73),
       'inlet':eye(202,-235,135,14,-15,10,72),
       'city':eye(-460,-932,548,318,0,71,58),
       'sleeve':eye(735,821,376,385,0,75,69),
       'old':eye(-494,-636,311,326,0,71,65),
       'lower':eye(195,931,-376,350,0,67,65),
       'rear':eye(-144,-167,37,65,72,28,83),
       'arch':eye(170,6,12,-10,5,17,92),
       'head':eye(183,-126,82,1,-12,13,67),
       'crane':eye(123,-141,31,-8,-36,7,73),
       'sling':eye(86,444,-162,-57,-8,32,61),
       'top':eye(354,3,921,348,0,68,67),
       'a':eye(-592,-431,233,209,42,25,66),
       'b':eye(216,16,51,70,100,69,67),
       'c':eye(44,-140,14,216,-75,2,52),
       'e':eye(125,-13,23,160,140,90,92),
       'r':eye(271,32,86,160,104,52,66),
       'w':eye(192,-12,14,95,80,72,56)
    }
    width,aa,cols=map(int,args[:3])
    fresh=args[3].startswith('~')
    files=args[3].lstrip('~').split(',')
    names=args[4:]
    def named(n):
        if n in setups:return setups[n]
        if n.startswith(('range','turn','back')):
            events=load(OUT/'tests/mast92/order.json')
            rec=load(OUT/'tests/mast92/samples.json')
            camera=min(rec,key=lambda s:abs(s['time']-events[n]['time']))['scene']
            assert camera['basis']=='relay'
            f=unit(camera['attitude'])
            y=unit(np.cross([0.,0.,1.],f))
            return np.array(camera['inBay'])*.01+f*7.25+np.cross(f,y)*1.87,f,y,80.
        a=r[n]
        return view(min(samples,key=lambda s:abs(s['time']-a['time'])))
    text,calls=geometry(files,fresh)
    results=artwork([named(n) for n in names],text,calls,width,aa)
    strip=Image.new('RGB',(width*cols,results[0].height*((len(results)+cols-1)//cols)))
    for i,im in enumerate(results):strip.paste(im,(i%cols*width,i//cols*im.height))
    mem=io.BytesIO()
    strip.save(mem,'JPEG',quality=92)
    print(base64.b64encode(mem.getvalue()).decode('ascii'))

if __name__=='__main__':
    main(sys.argv[1:])
