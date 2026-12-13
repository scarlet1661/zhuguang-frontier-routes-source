"""Offline illumination for unpowered station shells. Evaluate the original
construction code, build a shared acceleration structure, and integrate each
real rolled metal surface. All intermediate files remain in the private host.
"""
import os,sys,tempfile,subprocess,time,re
from pathlib import Path
import numpy as np
from PIL import Image
import orbit_verify as sim
from isolate import HERE,OUT,store,load,digest

def head():
    src=sim.cpp().replace('    void rolled(int32 First){','    TArray<int> Marks;\n    void rolled(int32 First){ Marks.Add(First);')
    assert src.count('Marks.Add')==1
    return src

def body(src):
    if 'struct Keel : OrbitPier' in src:
        frame=src[src.index('struct OrbitPier{'):src.index('// Farwatch. A transfer arc')]
        rail=src[src.index('struct ShipmentArm : OrbitPier'):src.index('// ZG-K01-FIRSTHAUL-LIGHTER-08')]
        terminals=src[src.index('struct Keel : OrbitPier'):src.index('UPrimitiveComponent* dawn(')]
        if 'void outboardReceiver(' in src:
            frame+=src[src.index('struct WFCultivationArc : OrbitPier'):src.index('struct Keel : OrbitPier')]
        return '#define FIRSTHAUL_SKY\n'+frame+rail+terminals
    return src[src.index('static void radiator(Metal& M)'):src.index('UPrimitiveComponent* relayEquipment(')]

def build(version,dry=True,source=None):
    s=source if source is not None else (OUT/(version+'-fixture/selection/WayfarerHangarSigns.cpp')).read_text('utf8')
    builder=body(s)
    rot=re.search(r'Tilt=FRotator\\?\(([-.0-9]+),([-.0-9]+),([-.0-9]+)\)',s)
    assert rot
    main='\nstatic constexpr double QuayEuler[]={'+','.join(rot.groups())+'};\n'
    import quay_bank
    large=quay_bank.full(version)
    sheet=(HERE/'yard_tiles.h').read_text('utf8')
    text=head()+builder+main+(quay_bank.bank(sheet) if large else sheet)+(HERE/'flux_core.inl').read_text('utf8')
    if 'void caissonFrame(' in builder:
        text=text.replace('1550,57,"RelayEquipment"','1670,57,"RelayEquipment"').replace('1550,2260,297,"Mooring"','1670,2420,297,"Mooring"').replace('2260,3528,49','2420,3528,49')
    bvh=(HERE/'ao_bvh.h').read_text('utf8')
    text=quay_bank.modify(text,version).replace('#include "ao_bvh.h"',quay_bank.insolation(bvh) if large else bvh)
    if 'void outboardReceiver(' in builder:
        from opposite import survey
        text=survey(text)
    output=OUT/('illumination-'+version)
    with tempfile.TemporaryDirectory(prefix='ZGFlux-',dir=OUT) as t:
        tmp=Path(t)
        VS,SDK,SET=sim.VS,sim.SDK,sim.SET
        env=dict(os.environ)
        env['INCLUDE']=';'.join([str(VS/'include')]+[str(SDK/'Include'/SET/k) for k in ('ucrt','um','shared')])
        env['LIB']=';'.join([str(VS/'lib/x64')]+[str(SDK/'Lib'/SET/k/'x64') for k in ('ucrt','um')])
        cl=VS/'bin/Hostx64/x64/cl.exe'
        env['PATH']=str(cl.parent)+';'+env['PATH']
        (tmp/'field.cpp').write_text(text,'utf8')
        start=time.perf_counter()
        for cmd in ([cl,'/nologo','/std:c++20','/O2','/fp:precise','/EHsc','/utf-8','field.cpp','/Fe:trace.exe'],[tmp/'trace.exe','count' if dry else 'light']):
            p=subprocess.run(cmd,cwd=tmp,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS,
                       env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=600)
            msg=p.stdout.decode('utf8','replace')
            print(msg[-2070:],round(time.perf_counter()-start,2),flush=True)
            if p.returncode:raise ValueError('light trace',p.returncode)
        if dry:return
        import json,hashlib
        records=[json.loads(x) for x in msg.splitlines() if x.startswith('{')]
        assert records and all(e['stamp'] for e in records)
        output.mkdir(exist_ok=True)
        png=output/'T_Shade.png'
        raw=np.fromfile(tmp/'flux.rgb',dtype=np.uint8).reshape(8192 if large else 4096,4096,4 if large else 3)
        print('atlas means',raw.mean((0,1)))
        Image.fromarray(raw).save(png,compress_level=2)
        store(output/'map.json',dict(charts=records,solid=hashlib.sha256(builder.encode()).hexdigest(),euler=rot.groups(),
             sha256=digest(png),code={k:digest(HERE/k) for k in ('yard_tiles.h','flux_core.inl','flux.py','ao_bvh.h','quay_bank.py')}))
if __name__=='__main__':
    build(sys.argv[1],('--light' not in sys.argv))
