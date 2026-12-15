"""Illustrations for the ship's transit folio. Compile the actual station
pressings with the same assembly coordinates as the interactive preview.
Metres, isolated, no game, no screenshots or captured player information.
"""
import sys,math,hashlib
from pathlib import Path
from PIL import Image
import numpy as np
from flux import body
from darkroom import source_set
from orbit_verify import compile_dump
from isolate import HERE,OUT,digest,store,load
from bookplate import unit
PATH=OUT/'folios'
VERSION='crossing133'
SITES=('haven','relay','meadow')
# Azimuth, elevation and roll in the authored local frame. The only
# editorial decisions allowed on the object's geometry are camera angles.
POSES={
'haven':[(11,18,15),(45,15,15),(-48,28,-17),(31,44,0),(-17,-27,21),(-122,29,-24)],
'relay':[(27,-11,-27),(-34,10,-14),(48,22,22),(-28,-16,-25),(-63,38,22),(131,-12,8)],
'meadow':[(-102,54,7),(-85,22,14),(50,32,6),(134,28,-30),(-145,22,-8),(-69,4,13)]}
def cutsource():
    s=body(source_set(VERSION))
    return s[:s.index('struct ShipmentArm')]+s[s.index('struct Keel : OrbitPier'):]
def pose(values):
    a,b,r=map(math.radians,values)
    f=-np.array([math.cos(a)*math.cos(b),math.sin(a)*math.cos(b),math.sin(b)])
    t=unit(np.cross([0.,0.,1.],f))
    t=t*math.cos(r)+np.cross(f,t)*math.sin(r)
    return f,t
def artist(port):
    return {
    'haven':'''{Metal shell;Crown yard(shell);
          yard.build();yard.headstock(false);stock(shell);}
        for(int di=1;di<4;++di){
            Metal group;Crown yard(group);yard.reserve();
            for(auto& sec:group.Sections)for(int i=0;i<sec.Vertex.Num();i++)sec.Vertex[i]=yard.orbit(sec.Vertex[i]*.01,di*.5*UE_PI)*100.;
            stock(group);
        }''',
    'relay':'''{Metal optics;Daybreak mirror(optics);mirror.instrument();stock(optics);}
        for(int di=0;di<Daybreak::Districts;++di){
            Metal block;Daybreak pier(block);pier.concourse();
            for(int id=-1;id<=1;id++)pier.warehouse(id);
            auto basis=pier.district(di);
            if(di)for(auto& sec:block.Sections)for(int i=0;i<sec.Vertex.Num();i++)sec.Vertex[i]=basis.at(sec.Vertex[i]*.01)*100.;
            stock(block);
        }''',
    'meadow':'''/*MEADOW*/{Metal st;WFCultivationArc truss(st);truss.build();
      for(int side:{-1,1}){
          drum(st,{1500,26500,10000},4400.,10000.,side);
          drum(st,{1500,24500,-5500},3000.,6600.,side);
      }
      aquifer(st);deckline(st);stock(st);}'''
    }[port]

# The long growing arc and the original two pressure drums belong to the
# same station. Use all seventeen mounted visual groups with their actual
# site-to-engine transform, including the indexed collector on the B shaft.
def garden():
    from station_contacts import ART,REFERENCE,SIGNATURE
    assert digest(REFERENCE)==SIGNATURE
    rows=load(REFERENCE)['pieces']
    names=[r['id'] for r in rows if r['station']=='meadow' and not r['contact']]
    assert len(set(names))==len(names)==17
    mat={'PaintGreen':2,'SolarCell':6,'StructureDark':1,'HullPanel':3,'PortAmber':7,
         'GreenhouseGlass':6,'Mirror':4,'WindowWarm':7,'HazardAmber':5,'Beacon':8,'RustPaint':2,'StarboardTeal':8}
    for n in names:
        p=ART/'obj'/(n+'_LOD0.obj')
        assert p.name.endswith('_LOD0.obj') and 'site-space metres' in p.open(encoding='utf8').readline()
        v=[];surface=None
        for row in p.read_text('utf8').splitlines():
            if row.startswith('v '):
                _,y,x,z=row.split()
                x,y,z=map(float,(x,y,z))
                if n.endswith('GreenhouseB_Mirrors'):
                    y,z=245+(z+55+2.6),-55-(y-245)
                v.append((x,y,z))
            if row.startswith('usemtl '):surface=mat[row.rsplit('_',1)[1]]
            if row.startswith('f '):
                assert surface is not None
                a,b,c=row.split()[1:]
                yield (surface,*v[int(a)-1],*v[int(b)-1],*v[int(c)-1])
def cropsteel():
    t=source_set(VERSION)
    drum=t[t.index('static void drum('):t.index('static void aquifer(Metal& M);')]
    roof=t[t.index('static void habitatWalk('):t.index('static bool localProduction(')]
    roof=roof.replace('FMath::CeilToInt','intceil').replace('FMath::RoundToInt','nearest')
    roof='int intceil(double a){return int(ceil(a));} int nearest(double a){return int(floor(a+.5));}\n'+roof
    roof+=t[t.index('static void aquifer(Metal& M){'):t.index('struct DockJacket:OrbitPier')]
    line=t[t.index('    storageYard(M);'):t.index('    M.mount(Owner,Room,Room,Exterior')]
    return '\n'+drum+'\n'+roof+'\nstatic void deckline(Metal& M){\n'+line+'\n}\n'
def grains():
    return np.array(list(garden()),dtype='<f4')
def placeprint(port,src,aa,w):
    if port!='meadow':return compile_dump(src,optimize=True,seconds=294)
    import json,tempfile
    # The binary stream lives only as long as the offline ray casting.
    with tempfile.TemporaryDirectory(prefix='ZG-Folio-') as folder:
        path=Path(folder)/'baseline.bin'
        parts=grains()
        parts.tofile(path)
        block="""{
        FILE* raw=nullptr;
        if(_wfopen_s(&raw,L"""+json.dumps(path.as_posix())+""",L"rb"))return 31;
        float row[10];int n=0;
        while(fread(row,sizeof row,1,raw)==1){
           tris.push_back({V3(row[1],row[2],row[3]),V3(row[4],row[5],row[6]),V3(row[7],row[8],row[9])});
           slot.push_back(int(row[0]));++n;
        }
        if(fclose(raw)||n!="""+str(len(parts))+""")return 32;
        }"""
        return compile_dump(src.replace('/*MEADOW*/',block),optimize=True,seconds=294)

def ingredients():
    s=cutsource()
    return dict(farm=hashlib.sha256(grains().tobytes()+cropsteel().encode()).hexdigest(),assembly=hashlib.sha256(s.encode()).hexdigest(),**{p:digest(HERE/p) for p in
                ('burnish.py','ao_bvh.h','sun_print.inl','slant.inl','berth_skin.inl','orbit_verify.py')})
def render(port,poses,w=528,aa=1,light=(-.46,-.92,.67)):
    src=cutsource()+(cropsteel() if port=="meadow" else "")+'''
#include <vector>
#include <thread>
#include <algorithm>
#include <atomic>
#include <memory>
#include <numeric>
struct Triangle {V3 a,b,c;};
static std::vector<Triangle> tris;
'''
    src+=(HERE/'ao_bvh.h').read_text('utf8').split('struct Emitter')[0]
    src+=(HERE/'sun_print.inl').read_text('utf8').split('static Vec bright')[0]
    surface=(HERE/'slant.inl').read_text('utf8').replace('float h=4200.f;','float h=15000.f;')
    # Keep a common long-lens scale within one museum print. Fit the full
    # silhouette to its page. Never stretch one axis to fill a layout.
    src+=surface.replace('int h=w*9/16;','''int h=w*3/4;
    FVector high(-1.e9,-1.e9,-1.e9),low(1.e9,1.e9,1.e9);
    for(auto& t:tris) for(auto& v:{t.a,t.b,t.c}){
        Vec p(v);
        auto x=p.dot(right),y=p.dot(up),z=p.dot(look);
        if(x<low.X)low.X=x;if(x>high.X)high.X=x;
        if(y<low.Y)low.Y=y;if(y>high.Y)high.Y=y;
        if(z<low.Z)low.Z=z;if(z>high.Z)high.Z=z;
    }
    float span=.5f*float(std::max(high.X-low.X,(high.Y-low.Y)*double(w)/h))/.963f;
    O=right*float(.5*(high.X+low.X))+up*float(.5*(high.Y+low.Y))+look*float(low.Z-440.);
    slope=span;''').replace('portrait(O,(look+right*px-up*py).unit(),','portrait(O+right*px-up*py,look,')
    src+='\nint main(){FILE* out;if(fopen_s(&out,"scan.bin","wb"))return 9;'+artist(port)+'\nprepare();\n'
    def vec(v):return 'Vec('+','.join('%.9ff'%n for n in v)+')'
    for k in poses:
        f,t=pose(POSES[port][k])
        sun=unit(f*light[0]+t*light[1]+np.cross(f,t)*light[2])
        src+='plate(out,Vec(0,0,0),'+','.join(map(vec,(f,t,sun)))+',1.f,%d,%d,0);\n'%(w,aa)
    src+='return fclose(out);}'
    raw=placeprint(port,src,aa,w)
    return np.frombuffer(raw,'u1').reshape(len(poses),w*3//4,w,4)
def proof(port):
    poses=list(range(len(POSES[port])))
    PATH.mkdir(exist_ok=True,parents=True)
    for k,a in zip(poses,render(port,poses,464)):
        im=Image.fromarray(a)
        assert im.getbbox() and im.getbbox()[1]>0
        im.save(PATH/(port+'-'+str(k)+'.png'),compress_level=2)
    print(port,'ok',flush=True)
EDITIONS={'haven':(3,1872,2),'relay':(0,1248,2),'meadow':(5,1248,2)}
def master():
    PATH.mkdir(exist_ok=True,parents=True)
    inputs=ingredients()
    results={}
    for port,(idx,w,aa) in EDITIONS.items():
        p=PATH/(port+'.png')
        fields=dict(inputs)
        if port!='meadow':fields.pop('farm')
        key=dict(source=fields,pose=idx,size=w,sub=aa)
        receipt=PATH/(port+'.json')
        prev=load(receipt) if receipt.is_file() else {}
        if prev.get('key')!=key or not p.is_file() or digest(p)!=prev.get('sha256'):
            a=render(port,[idx],w,aa)[0]
            im=Image.fromarray(a)
            x,y,r,b=im.getbbox()
            assert min(x,y)>0 and r<w and b<im.height
            im.save(p,compress_level=3)
            store(receipt,dict(key=key,sha256=digest(p),crop=[x,y,r,b]))
        results[port]=digest(p)
        print(port,results[port][:12],flush=True)
    store(PATH/'print.json',dict(inputs=inputs,art=results))
    return results
if __name__=='__main__':
    for p in sys.argv[1:] or SITES:proof(p)
