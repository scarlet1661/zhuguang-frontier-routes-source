"""Portable, minimal rebuild inputs for the measured cabin; no logs, screenshots or saves."""
import json,hashlib,zipfile
from pathlib import Path
from build import LAB
base=LAB/'Automation/Evidence'
out=base/'K01Interior1032/K01-HAB-H06R3-rebuild.zip'
def make():
    fields={'visible','queryId','shipRelativeTransform','lod0VerticesLocalCm','lod0Indices','shipBoundsCm'}
    files={}
    for path in ('K01Interior1031/proberail-M02R2-H05R2-C02',):
        p=path+'/geometry.json'
        doc=json.loads((base/p).read_bytes())
        items=[{k:v for k,v in q.items() if k in fields} for q in doc['items'] if q.get('visible') and q.get('lod0Indices')]
        files[p]=json.dumps({'items':items},separators=(',',':')).encode()
    for path in ('K01Interior1032/H06R3',):
        p=path+'/changes.json'
        files[p]=(base/p).read_bytes()
        assert hashlib.sha256((base/path/json.loads(files[p])['model']).read_bytes()).hexdigest()==json.loads(files[p])['modelSHA256']
    files['README.txt']='仅含1032增量。在空白工作区的 Automation/Evidence 下解压。直接导出需要同名 H06R3 模型，放到 changes.json 同目录并核对哈希。要重新生成则另取 H05R2 模型与 H05R2-rebuild-082055827ec6.zip 的几何和清单，不重复归档。K01_ROUND=1032。运行 model_h06.py、export_zone.py、cook.py H06R3。共享驾驶舱材质库和 1030 已验证容器沿用。'.encode('utf8')
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,data in files.items():
            m=zipfile.ZipInfo(name)
            m.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(m,data)
    with zipfile.ZipFile(out) as z:
        assert all(z.read(name)==data for name,data in files.items())
    print(out.name,out.stat().st_size)
if __name__=='__main__':make()
