"""Audit 5.9 against the union of effective packages, never a directory count.
The old mounted packages are read as an index only, never installed in UE5.9.
content here is a digest of the containing storage tuple and chunk identity.
Repacking is expected to change it. Package name and package ID must survive.
"""
from __future__ import annotations
from project59 import require,LAB,REL,OUT,HERE,load,store,digest,APP
from isolate import ROOT
import hashlib,re,sys
from cook_delta import compare
from pathlib import Path
from collections import Counter,defaultdict
import struct, io
def index(p):
    d=p.read_bytes()
    if d[:16]!=b'-==--==--==--==-' or d[16]!=8:raise ValueError(f'Unsupported local table {p.name}: {d[:17]}')
    s,n,count,w,m,z,b,bidx,parts,*rest=struct.unpack_from('<20I',d,20)
    if rest[6]&6 or bidx<4:raise ValueError(f'Expected a plain project directory in {p}')
    end=s+22*n+count*w+m*z+4*(rest[7]+rest[10])
    f=io.BytesIO(d[end:end+bidx])
    def num():return struct.unpack('<i',f.read(4))[0]
    def name():
        a=num()
        if a<0:return f.read(-a*2).decode('utf-16le').rstrip('\0')
        return f.read(a).decode('utf8').rstrip('\0')
    prefix=name()
    folders=[struct.unpack('<4i',f.read(16))for _ in range(num())]
    files=[struct.unpack('<3i',f.read(12))for _ in range(num())]
    names=[name()for _ in range(num())]
    result={}
    def scan(i,path):
        j,k,l,h=folders[i]
        while h>=0:
            nm,h,ref=files[h]
            key=path+names[nm]
            require(0<=ref<n and key not in result,('invalid directory entry',key))
            result[key]=d[s+ref*12:s+ref*12+12].hex()
        while k>=0:
            scan(k,path+names[folders[k][0]]+'/')
            k=folders[k][2]
    if folders:scan(0,prefix)
    require(len(result)==len(files),'incomplete TOC directory')
    return result

OLD=OUT/'H86-private.json'
LAST=OUT/'crossing169-fixture/inputs.json'
BASE='WayfarerCandidate-Windows.utoc'
LAMPS='K01ReadingColumnWash_804_P'
PIN='af18757733be7704b7cb181e6a4e92a823077281cd4cb241b95bfd2da651966d'
def layer(name):
    m=re.search(r'_(\d+)_P\.utoc$',name)
    return int(m[1])+1 if m else int(name.endswith('_P.utoc'))

def records():
    require(digest(OLD)=='e73a9e8d38cf3e81a77eabc9ac9be9824a4558c577f27fcbc4e303a0fef9408e','5.8 mount list changed')
    require(digest(LAST)=='ec929617178ec11a98197b06e3b6f8f3a77186d7e4ca64d64ab686eb21ea8c87','pre-upgrade input set changed')
    for source,root in [(load(OLD)['hashes'],ROOT),(load(LAST)['district'],None)]:
        for k,h in source.items():
            if not k.endswith('.utoc') or k.endswith('/global.utoc'):continue
            if root is not None:
                f=root/k
            else:
                f=next((x for x in sorted(OUT.glob('*/'+Path(k).name)) if digest(x)==h),None)
                require(f is not None,'unavailable 169 layer '+k)
            peers={ext:source[str(Path(k).with_suffix(ext).as_posix())]for ext in ('.utoc','.ucas','.pak')}
            # 972–995 replace the retired World271/269 artists' versions by directive.
            yield f, (2000 if root is None else layer(f.name)),peers

def packages(inputs):
    entries=[]
    selected={}
    for f,z,expected in inputs:
        values={ext:digest(f.with_suffix(ext))for ext in ('.utoc','.ucas','.pak')}
        if expected is not None:require(expected==values,('inconsistent package peers',f.name))
        seal=hashlib.sha256(''.join(values.values()).encode())
        for full,ref in index(f).items():
            item,sep,key=full.partition('/Content/')
            if full.startswith('../../../Engine/') or not key.endswith(('.umap','.uasset')):continue
            require(item in ('../../../K01Native','../../../HostProject','../../../WayfarerCandidate'),('unknown mounted project',full))
            require(sep and ref.endswith('01') and '..' not in key and '\\' not in key,('invalid package',full))
            payload=seal.copy()
            payload.update(bytes.fromhex(ref))
            entries.append(dict(object='/Game/'+key.rsplit('.',1)[0],layer=z,content=payload.hexdigest(),package_id=ref[:16]))
            if key not in selected or selected[key][0]<z:
                selected[key]=(z,f.name.lstrip('z').removesuffix('.utoc'))
    return entries,selected

def before():
    items,active=packages(records())
    # The installed 5.8 set contains two *superseded* 819 versions of the
    # warming plate icon. Audit and report both. Only 820 may enter this cook.
    old='/Game/Wayfarer/Meshes/batch_001_part_00197'
    plate=[e for e in items if e['object']==old]
    require(sorted(e['layer']for e in plate)==[0,819,820,820,821]
            and {e['package_id']for e in plate}=={'5ba51ddd807612b1'}
            and active[old[6:]+'.uasset']==(821,'K01WarmSurfaceIcon_820_P'),'changed 819 history')
    raw=compare(items,items,[],[])
    require({k:v for k,v in raw['issues'].items()if v}==
            {f'same_layer_conflict_{x}':[old]for x in ('before','after')},'unexpected legacy conflict')
    store(REL/'plate819.json',{'old':plate,'selected':821,'oldConflict':True})
    items=[e for e in items if not(e['object']==old and e['layer']==820)]
    verdict=compare(items,items,[],[])
    require(verdict['ok'],str({k:v[:3]for k,v in verdict['issues'].items()if v})[:550])
    require(len(active)==len(verdict['winners']['before']),'ambiguous source extensions')
    return items,active

def verify(dst):
    b,base=before()
    target=dst/APP/'Content/Paks'
    a,now=packages((p,0,None) for p in sorted(target.glob('*.utoc'))if p.stem!='global')
    check=compare(b,a,[],[])
    check.pop('winners')
    check['changes'].pop('content_changed')
    check['changes'].pop('content_unchanged')
    check['extensionDrift']=sorted(set(base)^set(now))
    store(REL/'mount-coverage.json',check)
    require(check['ok']and not check['extensionDrift'],('5.9 mount difference',check['counts']))
    return dict(files=len(now),report=digest(REL/'mount-coverage.json'))

if __name__=='__main__':
    if sys.argv[1:]:print(verify(Path(sys.argv[1])))
    else:
        a,b=before()
        print(len(a),len(b),len(set(k[1]for k in b.values())))
