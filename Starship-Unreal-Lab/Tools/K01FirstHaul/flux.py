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
        if 'struct RangePort' not in src and ('void outboardReceiver(' in src or 'struct Daybreak' in src):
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
    if 'void outboardReceiver(' in builder or 'struct Daybreak' in builder:
        from opposite import survey
        text=survey(text)
    if 'struct Daybreak' in builder:
        text=text.replace('Metal M;ObserverCity city(M);city.build();','Metal M;Daybreak city(M);city.instrument();')
        text=text.replace('Metal M;ShipmentArm arm(M);arm.build();','Metal M;Daybreak arm(M);arm.concourse();')
        text=text.replace('Frame f(group==1);','Frame f(false);')
        text=text.replace('0,3220,75,"RelayEquipment"','0,2100,114,"RelayEquipment"').replace('3220,4120,332,"Mooring"','2100,4120,344,"Mooring"')
        if version.startswith('crossing') and int(version[8:])>=127:
            text=text.replace('0,2100,114,"RelayEquipment"','0,2550,39,"RelayEquipment"').replace('2100,4120,344,"Mooring"','2550,4120,290,"Mooring"')
            # Dawn is a 3.11 km harbour. Preserve the close, player-scale
            # landing sheet separately. Density applies to the distant hull.
            # Rebalance the packed rows across all groups. Sampling rates
            # stay fixed. All four edges get recorded for runtime verification.
            text=text.replace('4120,7060,70,"HavenDistrict"','4120,7456,29,"HavenDistrict"')
            text=text.replace('7060,7728,123,"HavenPiers"','7456,7728,123,"HavenPiers"')
            if int(version[8:])>=129:
                for start,end in [('0,2550,39,"RelayEquipment"','0,2210,39,"RelayEquipment"'),
                                  ('2550,4120,290,"Mooring"','2210,3420,290,"Mooring"'),
                                  ('4120,7456,29,"HavenDistrict"','3420,7456,29,"HavenDistrict"')]:
                    assert start in text,start
                    text=text.replace(start,end)
    if 'struct RangePort' in builder:
        import bloom
        text=bloom.chart(text)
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
        import json,hashlib
        records=[json.loads(x) for x in msg.splitlines() if x.startswith('{')]
        if not records or not all(e['stamp'] and e['n']>0 and e['height']<=e['end']-e['base'] for e in records):
            raise ValueError('Lightmap allocation failed',records)
        if dry:return
        output.mkdir(exist_ok=True)
        png=output/'T_Shade.png'
        raw=np.fromfile(tmp/'flux.rgb',dtype=np.uint8).reshape(8192 if large else 4096,4096,4 if large else 3)
        print('atlas means',raw.mean((0,1)))
        Image.fromarray(raw).save(png,compress_level=2)
        store(output/'map.json',dict(charts=records,solid=hashlib.sha256(builder.encode()).hexdigest(),euler=rot.groups(),
             sha256=digest(png),code={k:digest(HERE/k) for k in ('yard_tiles.h','flux_core.inl','flux.py','ao_bvh.h','quay_bank.py')}))
if __name__=='__main__':
    build(sys.argv[1],('--light' not in sys.argv))
