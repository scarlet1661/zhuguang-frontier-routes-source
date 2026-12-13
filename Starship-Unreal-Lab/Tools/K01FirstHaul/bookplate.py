"""Offline solar study of the built structures, with compact penumbrae and planet fill."""
import io,sys,math,base64
from pathlib import Path
from port_profiles import np,Image,eye,geometry,PORTS,VIEWS,OUT,HERE,key
from sun_print import unit,compile_dump
from isolate import store,load,digest

def poses(port,num):
    mods,gaze,d=PORTS[port]
    a,b,r=map(math.radians,VIEWS[port][num])
    origin,f,t,fov=eye(*(np.array(gaze)+d*np.array([math.cos(a)*math.cos(b),math.sin(a)*math.cos(b),math.sin(b)])),*gaze,76)
    return origin,f,t*math.cos(r)+np.cross(f,t)*math.sin(r),fov

def build(port,views,w=2160,ss=1):
    geom,calls=geometry(PORTS[port][0].split(','))
    src=geom+'''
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
    src+=(HERE/'slant.inl').read_text('utf8')
    src+='\nint main(){FILE* out;if(fopen_s(&out,"scan.bin","wb"))return 9;'+calls+'\nprepare();\n'
    def vector(v):return 'Vec('+','.join('%.8ff'%n for n in v)+')'
    for index,star in views:
        o,f,t,fov=poses(port,index)
        light=unit(f*star[0]+t*star[1]+np.cross(f,t)*star[2])
        src+='plate(out,'+','.join(map(vector,(o,f,t,light)))+',%.10ff,%d,%d,0);\n'%(math.tan(math.radians(fov*.5)),w,ss)
    src+='return fclose(out);}'
    raw=compile_dump(src,optimize=True,seconds=192)
    a=np.frombuffer(raw,dtype='u1').reshape(len(views),w*9//16,w,4)
    out=[]
    for s in a:
        im=Image.fromarray(s);crop=im.getbbox()
        assert crop[0]>0 and crop[1]>0 and crop[2]<w and crop[3]<im.height,(port,crop,w)
        out.append(im.crop(crop))
    return out

def master():
    dst=OUT/'profiles96/solar'
    dst.mkdir(exist_ok=True,parents=True)
    proof=dst/'edition.json'
    prior=load(proof) if proof.exists() else {}
    marks={**key(),**{f:digest(HERE/f)for f in ['bookplate.py','slant.inl','dawn_habitat.inl']}}
    files={}
    for port,num,v,w,ss in [('haven',0,(-.084,-1.,.64),3584,2),('relay',3,(-.27,-.74,.56),2160,2),('meadow',0,(-.35,-.61,.91),2640,2)]:
        dest=dst/(port+'.png')
        if not dest.is_file() or prior.get('key')!=marks or prior.get('files',{}).get(port)!=digest(dest):
            result,=build(port,[(num,v)],w,ss)
            result.save(dest,compress_level=4)
        files[port]=digest(dest)
    store(proof,dict(key=marks,files=files))
    return dst

if __name__=='__main__':
    if sys.argv[1]=='master':print(master())
    else:
        shots=build('haven',[(0,s) for s in [(.9,-.47,-.3),(.74,-1.,.12),(.2,-1.,.47),(-.21,-1.,.52)]],1392)
        strip=Image.new('RGB',(shots[0].width*2,shots[0].height*2),'#101b2a')
        for n,k in enumerate(shots):strip.paste(k,((n%2)*k.width,(n//2)*k.height),k)
        buf=io.BytesIO();strip.save(buf,format='JPEG',quality=91)
        print(base64.b64encode(buf.getbuffer()).decode())
