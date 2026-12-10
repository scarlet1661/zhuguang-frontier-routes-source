"""Portable, minimal rebuild inputs for the measured cabin; no logs, screenshots or saves."""
import json,hashlib,zipfile
from pathlib import Path
from build import LAB
base=LAB/'Automation/Evidence'
out=base/'K01Interior1031/K01-HAB-H05R2-rebuild.zip'
def make():
    fields={'visible','queryId','shipRelativeTransform','lod0VerticesLocalCm','lod0Indices','shipBoundsCm'}
    files={}
    for path in ('K01Interior1030/mesh-M02R2-H02R1','K01Interior1030/table-M02R2-H02R1','K01Interior1031/probe-M02R2-H03R2-C02'):
        p=path+'/geometry.json'
        doc=json.loads((base/p).read_bytes())
        items=[{k:v for k,v in q.items() if k in fields} for q in doc['items'] if q.get('visible') and q.get('lod0Indices')]
        files[p]=json.dumps({'items':items},separators=(',',':')).encode()
    for path in ('K01Interior1030/H03R2','K01Interior1031/H05R2'):
        p=path+'/changes.json'
        files[p]=(base/p).read_bytes()
        assert hashlib.sha256((base/path/json.loads(files[p])['model']).read_bytes()).hexdigest()==json.loads(files[p])['modelSHA256']
    files['README.txt']=('将文件解到 Automation/Evidence 下的空白还原工作区。两个同名模型按 changes.json 的 SHA256 从网盘取回，去掉文件名末尾的哈希，分别放进对应目录。使用 Tools/K01Interior/model_h05.py 生成，或直接用 H05R2 配合 export_zone.py 重新导出。烹制时设置 K01_ROUND=1031，木纹和金属贴图由源码生成。').encode('utf8')
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,data in files.items():
            m=zipfile.ZipInfo(name)
            m.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(m,data)
    with zipfile.ZipFile(out) as z:
        assert all(z.read(name)==data for name,data in files.items())
    print(out.name,out.stat().st_size)
if __name__=='__main__':make()
