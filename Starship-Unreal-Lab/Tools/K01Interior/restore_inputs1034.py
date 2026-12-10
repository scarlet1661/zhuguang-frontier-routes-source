"""Portable, minimal rebuild inputs for the measured cabin; no logs, screenshots or saves."""
import json,hashlib,zipfile
from pathlib import Path
from build import LAB
base=LAB/'Automation/Evidence'
out=base/'K01Interior1032/K01-HAB-H08R2-rebuild.zip'
def make():
    fields={'visible','queryId','shipRelativeTransform','lod0VerticesLocalCm','lod0Indices','shipBoundsCm'}
    files={}
    for path in ('K01Interior1032/cookmap-M02R2-H07R2-C02','K01Interior1032/cookmap2-M02R2-H07R2-C02',):
        p=path+'/geometry.json'
        doc=json.loads((base/p).read_bytes())
        items=[{k:v for k,v in q.items() if k in fields} for q in doc['items'] if q.get('visible') and q.get('lod0Indices')]
        files[p]=json.dumps({'items':items},separators=(',',':')).encode()
    for path in ('K01Interior1032/H08R2',):
        p=path+'/changes.json'
        files[p]=(base/p).read_bytes()
        assert hashlib.sha256((base/path/json.loads(files[p])['model']).read_bytes()).hexdigest()==json.loads(files[p])['modelSHA256']
    for f in ['sweep.json','contacts.json','accepted.json','export-motion.json']:
        p='K01Interior1032/H08R2/'+f
        files[p]=(base/p).read_bytes()
    files['README.txt']='仅含 H08R2 增量。解压至主工程 Automation/Evidence，将同名模型放到 changes.json 同目录并核对 SHA256。重新制作依赖 H07R2-04ba9ef161cb 和 H07R2-rebuild-325946bc7984 的清单及上游几何。设置 K01_ROUND=1032 与 K01_APPLIANCE=1。按序使用 build.py、model_h08.py、sweep1034.py、export_zone.py、cook.py H08R2、capture.py appliance-M02R2-H08R2-C02 与 controls8-M02R2-H08R2-C02。'.encode('utf8')
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,data in files.items():
            m=zipfile.ZipInfo(name)
            m.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(m,data)
    with zipfile.ZipFile(out) as z:
        assert all(z.read(name)==data for name,data in files.items())
    print(out.name,out.stat().st_size)
if __name__=='__main__':make()
