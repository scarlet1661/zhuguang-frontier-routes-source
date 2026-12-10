"""Portable, minimal rebuild inputs for the measured cabin; no logs, screenshots or saves."""
import json,hashlib,zipfile
from pathlib import Path
from build import LAB
base=LAB/'Automation/Evidence'
out=base/'K01Interior1032/K01-HAB-H08R3D-rebuild.zip'
def make():
    files={}
    for path in ('K01Interior1032/H08R3D',):
        p=path+'/changes.json'
        files[p]=(base/p).read_bytes()
        assert hashlib.sha256((base/path/json.loads(files[p])['model']).read_bytes()).hexdigest()==json.loads(files[p])['modelSHA256']
    for f in ['sweep.json','contacts.json','spot-check.json','pairs.json','accepted.json','export-motion.json']:
        p='K01Interior1032/H08R3D/'+f
        files[p]=(base/p).read_bytes()
    files['README.txt']='仅含 H08R3D 增量。解压至主工程 Automation/Evidence，将同名模型放到 changes.json 同目录并核对 SHA256。重新制作依赖 H08R2-646ffee0cf61 和 H08R2-rebuild-0621b9510709，沿用 H07R2 的底本及上游依赖。需恢复 R2 的清单及上游几何。设置 K01_ROUND=1032 、K01_APPLIANCE=1、K01_CABINET=1。按序使用 build.py、model_h08_cabinet.py、sweep1034.py、pairs1035.py、export_zone.py、cook.py H08R3D（自动调用 finishes1035.py）、capture.py appliance-M02R2-H08R3D-C02 与 controls8-M02R2-H08R3D-C02。'.encode('utf8')
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,data in files.items():
            m=zipfile.ZipInfo(name)
            m.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(m,data)
    with zipfile.ZipFile(out) as z:
        assert all(z.read(name)==data for name,data in files.items())
    print(out.name,out.stat().st_size)
if __name__=='__main__':make()
