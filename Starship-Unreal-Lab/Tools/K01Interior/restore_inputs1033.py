"""Portable, minimal rebuild inputs for the measured cabin; no logs, screenshots or saves."""
import json,hashlib,zipfile
from pathlib import Path
from build import LAB
base=LAB/'Automation/Evidence'
out=base/'K01Interior1032/K01-HAB-H07R2-rebuild.zip'
def make():
    fields={'visible','queryId','shipRelativeTransform','lod0VerticesLocalCm','lod0Indices','shipBoundsCm'}
    files={}
    for path in ('K01Interior1032/utensil-M02R2-H06R3-C02',):
        p=path+'/geometry.json'
        doc=json.loads((base/p).read_bytes())
        items=[{k:v for k,v in q.items() if k in fields} for q in doc['items'] if q.get('visible') and q.get('lod0Indices')]
        files[p]=json.dumps({'items':items},separators=(',',':')).encode()
    for path in ('K01Interior1032/H07R2',):
        p=path+'/changes.json'
        files[p]=(base/p).read_bytes()
        assert hashlib.sha256((base/path/json.loads(files[p])['model']).read_bytes()).hexdigest()==json.loads(files[p])['modelSHA256']
    files['README.txt']='仅含 H07R2 增量。解压到工程的 Automation/Evidence。导出用同名模型，放到 changes.json 同目录并核对 SHA256。重新制作需要已归档的 H06R3-dbd60b24d49c 模型和 H06R3-rebuild-2a4028637bf9 的清单与上游几何。K01_ROUND=1032。运行 model_h07.py、export_zone.py、cook.py H07R2。复用 1032 隔离客户端和灯光。'.encode('utf8')
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,data in files.items():
            m=zipfile.ZipInfo(name)
            m.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(m,data)
    with zipfile.ZipFile(out) as z:
        assert all(z.read(name)==data for name,data in files.items())
    print(out.name,out.stat().st_size)
if __name__=='__main__':make()
