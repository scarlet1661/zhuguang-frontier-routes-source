"""K-01 · full size fixed shell, same survey axes and author meshes as Unreal.

Centimetres. X forward, Y starboard, Z up. Cross-sections use the real crew
envelope and gear openings. Do not alter historian FBXs or import the ship.
"""
from __future__ import annotations
from pathlib import Path
from dataclasses import dataclass
import json,sys
import numpy as np
from shipwright import PARTS,package,f,axes
from lookout import LAB,OUT,CACHE,HERE,digest,write,js,File,pbr,SITE,lib,tag
from lookout import package as put
REF=CACHE/'airframes.json'
STOCK=LAB/'SourceData'
def catalog(refresh=False):
    if refresh or not REF.exists():
        sys.path.insert(0,str(LAB/'Tools/K01HullFinish'))
        import geometry
        d=geometry.sources()
        for k in PARTS:
            path,row=package(k)
            d[k]=dict(row,fbx=str(path.resolve()))
        write(REF,json.dumps(d,ensure_ascii=False,default=str))
    return json.loads(REF.read_bytes())

@dataclass
class Skin:
    name:str
    pivot:np.ndarray
    p:np.ndarray
    n:np.ndarray
    idx:np.ndarray
    mat:np.ndarray
    slots:list
    @property
    def xyz(self):
        return self.p[self.idx]
    @property
    def center(self):
        return self.xyz.mean(axis=1)

def collect(table,keys):
    for k in keys:
        row=table[k]
        path=Path(row['fbx'])
        if digest(path)!=row['sha256']:raise RuntimeError(k+' differs from survey')
        obj=f.batch_models(path,{k})[k]
        yield object_mesh(k,row['pivotCm'],obj)

def object_mesh(k,pivot,m):
    assert np.all(m['sizes']==3) and m['N'].shape==(len(m['corners']),3)
    return Skin(k,np.array(pivot),m['V']*axes+pivot,
        m['N'].reshape(-1,3,3)*np.sign(axes),m['corners'].reshape(-1,3)[:,::-1],
        np.array(m['mat'],dtype=np.int32),list(m['slots']))

def engine():
    table={r['id']:r for r in json.loads((STOCK/'import-manifest.json').read_bytes())['parts']}
    old={'part_%05d'%i for i in [2485,2486,2509,2510,2511,2512,2513,2514,2517,2518,2519,2520]}
    source=STOCK/'FBX/batch_013.fbx'
    for k,obj in sorted(f.batch_models(source,old).items()):
        assert table[k]['fbx']==source.name
        yield object_mesh(k,table[k]['origin'],obj)

HARD=tuple(['part_02478','part_02479','batch_013_part_02507','batch_013_part_02515','batch_013_part_02516',
    'batch_010_part_01821','batch_010_part_01822','batch_010_part_01823',
    'batch_010_part_01838','batch_010_part_01839']+['part_%05d'%i for i in range(2525,2531)])
def frames():
    return {s.name:s for s in collect(catalog(),PARTS+HARD[:2])}
def stays():
    yield from engine()
    others=tuple(k for k in catalog() if ('_0245' in k or '_0246' in k or k in ('SM_K01_FlushSkin','SM_K01_FlushBay','SM_K01_Roof935Station')))
    yield from collect(catalog(),HARD[2:]+others)
    yield from airlock()

def airlock():
    from coaming import Cabin,pocket
    hub=Cabin()
    v,idx,_=pocket()
    def draw(k,v,i,s):
        p=v[:,[0,2,1]].astype('f8')*100.
        n=v[:,[3,5,4]][i]
        a,b,c=p[i].transpose(1,0,2)
        if np.median(np.sum(np.cross(b-a,c-a)*n.mean(axis=1),axis=1))<0:
            i=i[:,::-1]
        return Skin(k,np.zeros(3),p,v[:,[3,5,4]][i[:,::-1]],i,np.zeros(len(i),int),[s])
    yield draw('Coaming',v,idx.reshape(-1,3),'web')
    for item in hub.top['nodes']:
        k=item['name']
        if not k.startswith(('SM_PortSkin','SM_n01115','SM_n01127','SM_NativeFold','SM_Airlock_')):continue
        for v,i,ma in hub.get(k):
            label=ma.split('_')[-2]
            hue={'0232':'web','0233':'rim','0027':'window','0032':'well','Satin1033':'rail','0238':'rail'}.get(label,'deep')
            yield draw(k+'_'+label,v,i,hue)

# The color table is for the rigging inspection stand only. The shipping
# importer retains the slot names and native topology, including its decals.
groups=[
 ('primer','dcd4be',.46,.04,'mat_0239 K01_Ivory mat_k01port mat_k01starboardhull K01_Cover Skin Ivory Shell'),
 ('web','938c7b',.5,.1,'K01_PressFrame mat_0241 Frame K01_PanelPaint'),
 ('jade','899685',.49,.09,'K01_Sage K01_SageFrame BoxPaint Sage mat_k01hood588'),
 ('rim','484e4c',.44,.53,'K01_SkirtMetal K01_LipShade K01_CastSlate mat_0240 mat_k01stern'),
 ('rail','848b8b',.33,.72,'K01_FootSteel K01_TrimSteel Metal Overlap Petal Seat mat_0238'),
 ('bronze','615344',.33,.55,'mat_0244 mat_0243 K01_PumpSatin'),
 ('deep','242b2d',.62,.22,'mat_0237 K01_Graphite K01_Plenum K01_Liner K01_VentWell K01_WindowSeal mat_0202 mat_0203'),
 ('well','101619',.73,.08,'Well Sole Throat CutEdge Liner Shadow Return K01_SocketMatte'),
 ('ochre','c18033',.4,.15,'Key mat_0236 K01_SafetyOchre'),
 ('window','193036',.12,.42,'mat_0192 mat_0193 mat_0194'),
 ('chamber','345358',.38,.52,'mat_0213'),
 # Rolled / cast edges and dedicated elastomer have no transfer ink.
 ('toolLip','d9d1bb',.44,.053,''),
 ('toolBand','787c74',.39,.43,''),
 ('toolCast','474e50',.47,.44,''),
 ('toolGrip','252b2d',.69,.057,''),
 ('toolSteel','aab1b0',.32,.75,''),
 ('toolOxide','716e68',.49,.48,''),('toolSage','7a8375',.53,.11,'')]
def matlib():
    mats=[];lookup={}
    for j,(key,h,r,m,words) in enumerate(groups):
        col=np.power(np.frombuffer(bytes.fromhex(h),np.uint8)/255,2.2)
        mats.append(pbr(key,col,r,m,(.72,1,1) if key=='chamber' else (0,0,0)))
        for word in [key]+words.split():lookup[word]=j
    return File(mats),lookup

def emit(geos):
    doc,lut=matlib()
    root=doc.attach('K01')
    def togl(v):return v[..., [1,2,0]]*[1,1,-1]
    samples=[]
    for skin in geos:
        parts=[]
        which=np.array([lut[x]for x in skin.slots])[skin.mat]
        for s in np.unique(which):
            mask=which==s
            v=skin.p[skin.idx[mask,::-1]].reshape(-1,3)
            n=skin.n[mask].reshape(-1,3)
            packet=np.c_[togl(v-skin.pivot)*.01,togl(n)].astype('<f4')
            assert np.isfinite(packet).all()
            bits=np.ascontiguousarray(packet.round(6)).view(np.dtype('V24')).reshape(-1)
            _,idv,rebuild=np.unique(bits,return_index=True,return_inverse=True)
            parts.append((int(s),packet[idv],rebuild.reshape(-1)))
        doc.attach(skin.name,root,doc.mesh(skin.name,parts),at=togl(skin.pivot)*.01)
        samples.append([skin.name,len(skin.idx)])
    return doc.bytes(),samples

def stand(variants):
    lib()
    rows={}
    for key,values in variants.items():
        buf,report=emit(values)
        rows[key]=put('kes-'+key,buf)
        print(key,len(report),len(buf),sum(i for k,i in report))
    if 'tern' in rows and 'kite' not in rows:
        from fittings import preview
        rows['motion']=preview()
    write(SITE/'红隼.html',(HERE/'keelroom.html').read_text('utf8'))
    write(SITE/'loft-bank.js','window.partsReady('+js(rows)+');\n')
if __name__=='__main__':
    stand({'base':frames().values(),'hardware':stays()})
