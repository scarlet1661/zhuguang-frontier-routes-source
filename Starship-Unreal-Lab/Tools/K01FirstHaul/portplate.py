"""Opening print, perspective through the actual Qiming assembly.
Only the camera and the key light differ from the long-lens register."""
from burnish import (PATH, HERE, Image, np, pose, cutsource, artist, unit, placeprint, store, load,
                     digest)
import sys

# degrees in shipyard coordinates, roll, horizontal field of view
VIEWS=((31,44,0,54), (62,18,-22,65), (53,-24,24,55), (12,28,36,62),
       (121,-14,-18,62),(43,14,-15,59),(-41,20,-19,54),(-162,-12,19,66),
       (-116,26,-25,59), (148,21,-16,65), (73,32,-33,48), (110,29,26,36),
       (53,18,-21,61))
SELECTED=12
# Intersect the allowable camera position intervals. Compute the
# closest admissible distance once, in perspective, using the full station.
FIT="""
    int h=w*3/4;
    const float tx=.954f*slope,ty=tx*h/w;
    float xmin=1.e9f,xmax=-xmin,ymin=xmin,ymax=-xmin,zmin=xmin;
    for(auto& t:tris) for(auto& v:{t.a,t.b,t.c}){
        Vec a(v);
        float x=a.dot(right),y=a.dot(up),z=a.dot(look);
        xmin=fminf(xmin,x+tx*z);xmax=fmaxf(xmax,x-tx*z);
        ymin=fminf(ymin,y+ty*z);ymax=fmaxf(ymax,y-ty*z);
        zmin=fminf(zmin,z);
    }
    const float r=fmaxf(14.f-zmin,fmaxf((xmax-xmin)/(2.f*tx),(ymax-ymin)/(2.f*ty)));
    O=right*(.5f*(xmin+xmax))+up*(.5f*(ymin+ymax))-look*r;
"""
def shoot(indices,width,samples):
    source=cutsource()+'''
#include <atomic>
#include <vector>
#include <thread>
#include <memory>
#include <algorithm>
#include <numeric>
struct Triangle {V3 a,b,c;};
static std::vector<Triangle> tris;
'''
    source+=(HERE/'ao_bvh.h').read_text('utf8').split('struct Emitter')[0]
    source+=(HERE/'sun_print.inl').read_text('utf8').split('static Vec bright')[0]
    surface=(HERE/'slant.inl').read_text('utf8')
    assert surface.count('int h=w*9/16;')==1
    source+=surface.replace('int h=w*9/16;',FIT).replace('float h=4200.f;','float h=15000.f;')
    source+='\nint main(){FILE* out;if(fopen_s(&out,"scan.bin","wb"))return 9;'+artist('haven')+'\nprepare();\n'
    def vec(v):return 'Vec('+','.join('%.9ff'%n for n in v)+')'
    for index in indices:
        a,b,r,angle=VIEWS[index]
        f,t=pose((a,b,r))
        sun=unit(-f*.32-t*.86+np.cross(f,t)*-.29)
        proj=np.tan(np.radians(angle*.5))
        source+='plate(out,Vec(0,0,0),'+','.join(map(vec,(f,t,sun)))+',%.8ff,%d,%d,0);\n'%(proj,width,samples)
    source+='return fclose(out);}'
    raw=placeprint('haven',source,samples,width)
    return np.frombuffer(raw,'u1').reshape(len(indices),width*3//4,width,4)

def paint(photo=SELECTED):
    image=PATH/'morning.png'
    record=image.with_suffix('.json')
    key=signature(photo)
    old=load(record)if record.is_file()else {}
    if image.is_file() and old.get('key')==key and old.get('sha256')==digest(image):
        return image
    im=Image.fromarray(shoot([photo],2032,2)[0])
    x,y,u,v=im.getbbox()
    assert x>0 and y>0 and u<im.width and v<im.height
    im.save(image,compress_level=3)
    store(record,dict(key=key,sha256=digest(image),bounds=[x,y,u,v]))
    return image

def signature(photo=SELECTED):
    from hashlib import sha256
    return dict(scene=sha256((cutsource()+artist('haven')).encode()).hexdigest(),
       lens=list(VIEWS[photo]),code={k:digest(HERE/k)for k in ['portplate.py','slant.inl','sun_print.inl','ao_bvh.h','burnish.py']})

if __name__=='__main__':
    if 'proof' in sys.argv:
        indices=list(range(len(VIEWS)))
        for k,img in zip(indices,shoot(indices,416,1)):
            Image.fromarray(img).save(PATH/f'engraved-{k}.png')
        print('Proofs',len(indices))
    else:print(paint())
