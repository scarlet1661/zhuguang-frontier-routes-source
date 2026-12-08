"""Narrow independent check of the two frozen FBX files and mirror contact claims."""
import importlib.util
import json
import numpy as np
from PIL import Image
import material_adapter as a

def run():
    path=a.PACKAGE.parent/'candidate-port-section-p0/source/k1_fbx.py'
    loader=importlib.util.spec_from_file_location('approved_fbx_reader',path)
    f=importlib.util.module_from_spec(loader);loader.loader.exec_module(f)
    spec=a.specification();a.validate_spec(spec,a.DIGEST)
    models={};result={}
    for pid,item in spec['parts'].items():
        p=a.source_file(item['fbx']);top=f.parse_fbx(p);items=f.batch_models(p,top=top)
        a.require(len(items)==1,'One mesh per file required')
        m=next(iter(items.values()));models[pid]=m
        t=f.triangles(m);xyz=m['V'][m['corners'][t]]
        area=np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)
        a.require(np.isfinite(xyz).all() and (area>1e-14).all(),'Invalid or degenerate triangle')
        a.require(m['slots']==a.SLOTS[pid] and len(m['UV'])==2,'Slots or UV layers differ')
        a.require(all(np.isfinite(v).all() for v in m['UV'].values()),'Nonfinite UV')
        a.require(np.isfinite(m['N']).all() and np.max(abs(np.linalg.norm(m['N'],axis=1)-1))<.002,'Invalid explicit normal')
        a.require(f.global_settings(top)['UnitScaleFactor']==[100.0],'Unexpected FBX units')
        a.require(np.max(abs(np.asarray(m['lcl']['Lcl Rotation'])-[0.,0.,180.]))<.00001,'Unexpected node rotation')
        result[pid]=dict(triangles=len(t),slots=m['slots'],uvLayers=list(m['UV']),minimumDoubleAreaM2=float(area.min()))
    a.require(result['part_02479']['triangles']==1658 and result['part_02488']['triangles']==2332,'Triangle counts differ')
    original=a.LAB/'SourceData/FBX/batch_013.fbx'
    source=f.batch_models(original,wanted={'part_02479'})['part_02479']
    contacts=a.r.read(a.source_file('data/cowl-mirror.json'))['contacts']['snappedList']
    a.require(len(contacts)==90 and len({r['sourceVertex'] for r in contacts})==90,'Contact index coverage differs')
    errors=[np.linalg.norm(source['V'][r['sourceVertex']]-models['part_02479']['V'][r['candidateVertex']])*100 for r in contacts]
    a.require(max(errors)<.001,'Right cowl contacts moved from right original')
    textures={}
    for key,name in spec['textures'].items():
        with Image.open(a.source_file(name)) as im:
            im.load();a.require(im.size==(2048,2048) and im.mode in ('RGB','RGBA'),'Unexpected texture format')
            textures[key]=dict(size=list(im.size),mode=im.mode)
    out=a.LAB/'Automation/Evidence/Exterior415/cpu.json'
    a.require(not out.exists(),'Existing CPU evidence retained')
    report=dict(passed=True,parts=result,textures=textures,rightSourceContacts=90,maxContactErrorCm=float(max(errors)),
                candidateManifestSha256=a.DIGEST,readerSha256=a.sha(path),gpuVerified=False,installed=False)
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
    print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':run()
