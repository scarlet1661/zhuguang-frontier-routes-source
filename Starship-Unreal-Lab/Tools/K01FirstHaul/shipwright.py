"""One set of hull drawings for the K-01. Read only the four mounted fixed meshes.
Drawing axes are vessel centimetres: bow +X, starboard +Y, up +Z.
"""
import json,sys,tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from isolate import HERE,LAB,OUT,store,digest
from orbit_verify import compile_dump
sys.path.insert(0,str(HERE.parent))
from K01HullSkin950.model import f,axes

PARTS=('part_02484','SM_K01_ForwardShell829','part_02487','part_02488')
MODELS=('K01DorsalMould','K01HullGeometry')
# Canonical order of the actual sections on the joined vessel (not LUT IDs).
def package(code):
    idx=PARTS.index(code)
    path=OUT.parent/MODELS[int(idx>0)]/'model'
    man=json.loads((path/('rows.json' if idx else 'row.json')).read_bytes())
    row=man[code] if idx else man
    src=path/(code+'.fbx')
    assert digest(src)==row['sha256'] and row['sha256'].startswith(('06c7108db8','fd53c2f339','37c88beede','faa5776111')[idx])
    return src,row

def surfaces():
    names=['']
    cloud=[]
    for key in PARTS:
        src,row=package(key)
        mesh=f.batch_models(src,{key})[key]
        v=mesh['V']*axes+np.array(row['pivotCm'])
        assert (mesh['sizes']==3).all()
        slots=list(mesh['slots'])
        for name in slots:
            if name not in names:names.append(name)
        imat=np.array([names.index(n) for n in slots])[mesh['mat']]
        cloud.append(np.column_stack((v[mesh['corners']].reshape(-1,9),imat,
                                       np.zeros(len(imat))+1+PARTS.index(key))))
    return np.vstack(cloud).astype('<f4'),names

# Nested drawings. Port negative Y, looking across to starboard. Top, bottom,
# bow and stern are drawn along increasing vessel coordinates.
PLAN=[(0,1,2,1,-1224,704,2352,1408),
      (0,2,1,-1,-1224,416,2352,576),
      (0,2,1,1,-1224,416,2352,576),
      (1,2,0,1,-704,416,1408,576),
      (1,2,0,-1,-704,416,1408,576),
      (0,1,2,-1,-1224,704,2352,1408)]
def scans(ratio=.5,ao=False,views=range(6),*,source=None,plan=PLAN):
    v,names=surfaces() if source is None else source
    scale=[ratio]*len(plan) if np.isscalar(ratio) else ratio
    with tempfile.TemporaryDirectory(prefix='ZG-Sheet-') as folder:
        path=Path(folder)/'body.bin'
        path.write_bytes(v.tobytes())
        setup='\n'.join('   render('+','.join(str(i) for i in (*plan[j],scale[j],int(ao)))+');' for j in views)
        src=(HERE/'shipscan.inl').read_text('utf8').replace('@PATH@',str(path).replace('\\','/')).replace('@NF@',str(len(v))).replace('@CALLS@',setup)
        raw=compile_dump(src,True,seconds=190)
    arr=[]
    k=0
    for j in views:
        w,h=[round(x*scale[j]) for x in plan[j][-2:]]
        bytesz=w*h*8
        arr.append(np.frombuffer(raw,dtype=[('depth','<f4'),('slot','u1'),('piece','u1'),('ao','u1'),('face','u1')],count=w*h,offset=k).reshape(h,w))
        k+=bytesz
    assert k==len(raw)
    return arr,names

ink=['07090E','DCBC98','6B7F63','939AA3','FFB32E','37C3A2','D73782','6B7F32','FCF6CB','646776','295466',
     '425779','FFA18B','A74D31','484971','93498B','A6CA9F','162B41','6F9E81','3584B1','DEF05D','937D6F','AFBDCC','33EA33','AF6993','6F9589']
def proof(detail=0.5):
    data,names=scans(detail,True)
    count=round(detail*2352)
    lut=np.array([list(bytes.fromhex(name)) for name in ink])
    im=Image.new('RGB',(count,sum(ch.shape[0] for ch in data)+16*len(names)+10),'#080a0d')
    y=0
    for j,ch in enumerate(data):
        a,b,c,d,x0,y0,_,_=PLAN[j]
        shade=np.where(ch['slot'],np.maximum(ch['ao']*.003+.23,0)*(.5+.0021*ch['face']),1)
        picture=Image.fromarray(np.minimum(lut[ch['slot']]*shade[...,None],255).astype('uint8'))
        pen=ImageDraw.Draw(picture)
        for x in range(-1200,1201,100):
            for z in range(-700,701,100):
                u=round((x-x0)*detail);v=round((y0-z)*detail)
                if 0<=u<picture.width and 0<=v<picture.height:
                    pen.line((u-2,v,u+2,v),'#66BFFF')
                    pen.line((u,v-2,u,v+2),'#66BFFF')
                    if z==y0//100*100:pen.text((u+1,1),str(x))
                    if x==x0//100*100+100:pen.text((0,v),str(z))
        im.paste(picture,(0,y))
        y+=picture.height
    pen=ImageDraw.Draw(im)
    for i,n in enumerate(names):
        pen.rectangle((10,y,89,y+12),'#'+ink[i])
        pen.text((98,y),str(i)+' '+n)
        y+=16
    return im

if __name__=='__main__':
    import io,base64
    im=proof()
    buf=io.BytesIO()
    im.save(buf,format='JPEG',quality=92)
    print(base64.b64encode(buf.getvalue()).decode())
