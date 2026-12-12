"""Cook only add-on meshes. The staged R34 client already supplies the referenced finishes."""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from build import LAB, HERE, OUT

sys.path.insert(0, str(LAB/"Tools/K01HelmIntegration/offline"))
import r34_native as baseline
from Workflow.builds import load, write, digest
from Workflow.resource_budget import reserve, acceptance_session

R34 = baseline.OUT
PACKS = {"H": ("Habitat", 998), "M": ("Engineering", 996), "C": ("Cargo", 997)}
SURFACES = {
    "weave":"K01 service bridge | dark rubberized woven boxing", "fine":"K01 hand | fine-grain cabinet enamel",
    "mat_0026":"Cabin | warm grey glass-reinforced trim","mat_0034":"E2 | turned stainless",
    "mat_0231":"K01 quadrant | graphite blue cast enamel","mat_0236":"E2 | amber phenolic",
    "mat_0003":"E2 | bead blasted alloy", "mat_0004":"Cabin | warm grey glass-reinforced trim",
    "mat_0012":"Cabin | champagne anodised retainer", "mat_0027":"Cabin | compressed shadow seal",
    "mat_0028":"Sidewall | desaturated enamel", "mat_0032":"Rebate | EPDM",
    "mat_0081":"E2 | turned stainless", "mat_0230":"E2 | nitrile seals",
    "mat_0232":"Cabin | warm grey glass-reinforced trim", "mat_0233":"Cabin | charcoal anodised rail",
    "mat_0234":"Sidewall | desaturated enamel", "mat_0235":"Pedal well | bonded charcoal phenolic grit",
    "mat_0238":"Field | directionally brushed clip steel",
    "graphite":"K01 quadrant | graphite blue cast enamel", "amber":"E2 | amber phenolic",
    "mat_0033":"E2 | amber phenolic",
}

def prepare(zone):
    folder = OUT / zone
    name, number = PACKS[zone[0]]
    root = f"/Game/K01{name}Native"
    catalog = load(R34/"materials-source.json")
    materials = {}
    from finishes1038 import BASE, KEYS, SHARED, bake as industrial
    baked=set()
    for key, entry in load(folder/"materials-source.json").items():
        finish=SHARED.get(key,key)
        if key in ('Prism1064','Reeded1065','Laminate1079'):
            materials[entry["code"]]=root+'/MI_'+key
            continue
        if zone.startswith(BASE+'19') and finish in KEYS:
            if finish not in baked:
                industrial(folder,finish)
                baked.add(finish)
            materials[entry["code"]]=root+"/MI_"+finish
            continue
        if key in ("Liner1037","Tread1037"):
            from finishes1037 import bake
            bake(folder,key)
            materials[entry["code"]]=root+"/MI_"+key
            continue
        if key in ("Deck1036","Ivory1036","Anodic1036","Twill1036","Canvas1036",):
            from finishes1036 import bake
            bake(folder,key)
            materials[entry["code"]]=root+"/MI_"+key
            continue
        if key in ("Coat1035","Glaze1035","Tin1035"):
            from finishes1035 import bake
            bake(folder,key)
            materials[entry["code"]]=root+"/MI_"+key
            continue
        if key=="Satin1033":
            from satin1033 import bake
            bake(folder)
            materials[entry["code"]]=root+"/MI_"+key
            continue
        if key in ("Enamel1032","Basin1032","Linen1032"):
            from finishes1032 import bake
            bake(folder,key)
            materials[entry["code"]]=root+"/MI_"+key
            continue
        if key=="wood1031":
            from board1031 import bake
            bake(folder)
            materials[entry["code"]]=root+"/MI_Wood1031"
            continue
        if key=="wear1031":
            from anodize1031 import bake
            bake(folder)
            materials[entry["code"]]=root+"/MI_Mess1031"
            continue
        if key in ('Frost1037','OpalPort1035','OpalStar1035'):
            materials[entry["code"]]=root+"/MI_"+key
            continue
        code = catalog[SURFACES[key]]["code"]
        materials[entry["code"]] = "/Game/K01HelmNative/Materials/MI_" + code[2:]
    galley_r2 = '64B65A66A' in zone
    if zone.endswith('63A') or galley_r2:
        from galley1063 import apply_maps, apply_revision
        apply_maps(folder)
        if galley_r2:
            apply_revision(folder)
    modules = load(folder/"runtime.json")["modules"]
    objects = load(folder/"source-map.json")["objects"]
    for row in modules:
        if row["name"].startswith("bay") and row["name"][3:5] in ("0_","1_","3_"):
            row["cargoMount"]={"slot":int(row["name"][3]),"rule":row["name"][5:]}
        if row["name"] in ("n01115","n01127"): row["movesWith"]=row["name"]
        if row["name"] in ("PortSkinAft84","PortSkinFwd84"):
            row["movesWith"]={"PortSkinAft84":"n01115","PortSkinFwd84":"n01127"}[row["name"]]
        row["asset"] = root + "/" + row["asset"].split("/")[-1]
        boxes = [o["nativeBounds"] for o in objects if o["module"] == row["name"]]
        row["bounds"] = [[fn(b[side][i]*sign for b in boxes for side in (0,1))
                          for i,sign in enumerate([1,-1,1])] for fn in (min,max)]
    meta={}
    if '47CD48' in zone:
        assert [o['object'] for o in objects if o['module']=='Sleep curtain' and any(p[0]=='Twill1036' for p in o['primitiveRanges'])]==['H22 | Sleep curtain | tied curtain']
        meta['clothMotion']=True
        if '47CD48B3' in zone:meta['pleatResponse']=True
        if '54A55A' in zone or '54A55B' in zone:meta['hemTorsion']=True
        if '54A55B' in zone:meta['warpConstraint']=True
    if zone.startswith(("H06","H07","H08")):
        meta["retire"]=load(folder/"changes.json")["retire"]
        old=(167,169,174,176,201,1416,1417)
        if zone.startswith(("H07","H08")):old+=(179,1332,1333,1343,1344,1348)
        if zone.startswith("H08"):old+=(162,168,170,172,173,175,178,202,203,1334,1336,1337,1338,1339,1340,1341,*range(1385,1401),*range(1418,1422))
        if zone.startswith("H08R3DHab14"):old+=(160,161,1296,1297,1298,1307,1308,1309,1310)
        if zone.startswith("H08R3DHab14F18") or zone in ("H08R3DHab14D","H08R3DHab14E","H08R3DHab14F"):old+=tuple(range(1937,1942))
        if zone=="H08R3DHab14F" or zone.startswith("H08R3DHab14F18"):old+=(1360,1361)
        if "22C21C" in zone:old+=(1409,)
        if "22DEF23" in zone:
            factory={r["name"]:r['triangles'] for r in modules if r['name'].startswith('DiningFactory')}
            chair='48B3R50A' in zone
            if chair:
                meta['seatLibraries']=load(folder/"changes.json")['seatLibraries']
                assert {key:val['manifest'] for key,val in meta['seatLibraries'].items()}=={
                    'load':'ebc78e90af46eb85565848e038858dd22eae3eb9b2fa8bef038bd0c4b2d8bf0f',
                    'frame-r2':'5e2fbaf575a4df4008870534810c3f7ef9e1af4a160f4156c69f54b60d454fe4'}
                assert [o['object'] for o in objects if o['module']=='DiningFactory3']==['H22 | Folding seat | seat cushion']
            expected=[80,592,3392,16626,1064,864,1500] if chair else [80,592,2912,3646,1064,864,716]
            if '53B54A' in zone:
                meta['underFrame']=load(folder/'changes.json')['underFrame']
                assert chair and meta['underFrame']['library']=='256dc7033da83a88ca900e47d5850e5c85c1990c1d9b9899b25f5c1df0014623'
                expected=[80,592,7288,16626,1064,472,3816]
            assert [factory['DiningFactory%d'%i] for i in range(7)]==expected
            assert 'DiningFactory9' in factory and 'DiningFactory8' in factory
            old+=(180,)
        if "73D74B79" in zone or "74B78A79" in zone:
            old+=(1090,1093,1102,1117,1121,1126,1127,1128,1148,2239,2436,2439)
        if '81A83A84' in zone:
            assert {k["name"] for k in modules if k["name"].startswith("PortSkin")}=={"PortSkinAft84","PortSkinFwd84"}
            old+=(1097,1108)
        if sorted(meta["retire"])!=sorted("part_%05d"%x for x in old):raise ValueError("unapproved galley substitution")
    write(folder/"spec.json",dict(**meta,root=root, modules=modules, materials=materials,
         container=f"K01{name}Native_{number}_P"))

def package(host, zone):
    folder = OUT / zone
    pkg = folder / "pack"
    pkg.mkdir(exist_ok=True)
    spec = load(folder/"spec.json")
    cooked = host.host/"Saved/Cooked/Windows"
    meta = cooked/"K01Native/Metadata"
    name = spec["container"]
    source = cooked/"K01Native/Content"/spec["root"].split("/")[-1]
    files = sorted(f for f in source.rglob("*") if f.is_file())
    expected = {r["asset"].split(".")[-1] for r in spec["modules"]}
    extras=set()
    if spec["root"]+"/MI_Mess1031" in spec["materials"].values():
        extras={"MI_Mess1031","T_Mess1031_BaseColor","T_Mess1031_ORM","T_Mess1031_Normal"}
    if spec["root"]+"/MI_Wood1031" in spec["materials"].values():
        extras.update({"MI_Wood1031","T_Wood1031_BaseColor","T_Wood1031_ORM","T_Wood1031_Normal"})
    for finish in ("Walk1045","Touch1045","Percale1041","Seal1038","Cast1038","Mould1038","Liner1037","Tread1037","Deck1036","Ivory1036","Anodic1036","Twill1036","Canvas1036","Coat1035","Glaze1035","Tin1035","Satin1033","Enamel1032","Basin1032","Linen1032"):
        if spec["root"]+"/MI_"+finish in spec["materials"].values():
            extras.add("MI_"+finish)
            extras.update("T_"+finish+"_"+channel for channel in ("BaseColor","ORM","Normal"))
    for lens in ("MI_Frost1037","MI_OpalPort1035","MI_OpalStar1035"):
        if spec["root"]+"/"+lens in spec["materials"].values():extras.add(lens)
    if spec.get('clothMotion'):extras.update({'M_Fabric1048','MI_Sway1048'})
    for finish in ('Prism1064','Reeded1065','Laminate1079'):
        if spec['root']+'/MI_'+finish in spec['materials'].values():extras.update({'M_'+finish,'MI_'+finish})
    assets={f.stem for f in files if f.suffix==".uasset"}
    if assets != expected|extras:
        raise ValueError(f"Cooked set mismatch {zone}: {assets ^ (expected|extras)}")
    for listing,virtual in [("io","K01Native"),("pak","WayfarerCandidate")]:
        lines = [f'"{f}" "../../../{virtual}/{f.relative_to(cooked/"K01Native").as_posix()}"' for f in files]
        (pkg/(listing+".txt")).write_text("\n".join(lines)+"\n", encoding="utf8")
    with tempfile.TemporaryDirectory(dir=pkg) as temp:
        fresh = Path(temp)
        commands = pkg/"commands.txt"
        commands.write_text(f'-Output="{fresh/(name+".utoc")}" -ContainerName={name} -ResponseFile="{pkg/"io.txt"}"\n', encoding="utf8")
        host.run(zone+"-io",[host.unrealpak,host.project,f"-CreateGlobalContainer={fresh/'global.utoc'}",
            f"-CookedDirectory={cooked}",f"-Commands={commands}",f"-ScriptObjects={meta/'scriptobjects.bin'}",
            f"-PackageStoreManifest={meta/'packagestore.manifest'}","-unattended","-notraceserver"])
        host.run(zone+"-pak",[host.unrealpak,fresh/(name+".pak"),f"-Create={pkg/'pak.txt'}","-unattended","-notraceserver"])
        paths = [name+ext for ext in (".pak",".utoc",".ucas")]
        for p in paths:
            os.replace(fresh/p,pkg/p)
    write(folder/"cooked.json",dict(files={p:digest(pkg/p) for p in paths}, glb=digest(folder/"K01-helm.glb"),
                                    modules=len(expected), audit=load(OUT/"imported.json")[zone]))

def worker(zones):
    with tempfile.TemporaryDirectory(prefix="zone-cook-",dir=OUT) as scratch:
        baseline.OUT = Path(scratch)
        try:
            cook_zones(zones)
        finally:
            logs = baseline.OUT/"logs"
            if logs.exists():
                shutil.copytree(logs, OUT/"logs"/("-".join(zones)), dirs_exist_ok=True)

def release_duplicate_maps(zone):
    # The H24 alcove studies reuse the verified 68A finish set. Only the cook
    # reads these staging PNGs; prepare() recreates them before each UE import.
    before, marker, _ = zone.partition('68A69A')
    if not marker or not zone.isalnum():
        return
    folder, reference = OUT/zone, OUT/(before+'68A')
    cooked = load(folder/'cooked.json')
    if not all(digest(folder/'pack'/k)==v for k,v in cooked['files'].items()):
        raise ValueError('Incomplete cooked package: '+zone)
    removed = {}
    for png in folder.glob('T_*.png'):
        original = reference/png.name
        if png.is_symlink() or not original.is_file() or original.is_symlink():
            continue
        if original.stat().st_size!=png.stat().st_size:
            continue
        match = digest(original)
        if digest(png)!=match:
            continue
        removed[png.name] = dict(sha256=match,bytes=png.stat().st_size)
        png.unlink()
    if removed:
        write(folder/'cook-map-copies.json',dict(reference=reference.name,files=removed))

def cook_zones(zones):
    host = baseline.private_host()
    host.env["K01_NATIVE_OUT"] = str(OUT)
    for subdir in ["Materials", "Textures"]:
        source = R34/"host/Content/K01HelmNative"/subdir
        dest = host.host/"Content/K01HelmNative"/subdir
        if not dest.exists():
            shutil.copytree(source,dest)
    config = host.host/"Config/DefaultGame.ini"
    settings = config.read_text().split("+DirectoriesToAlwaysCook")[0]
    for zone in zones:
        prepare(zone)
        root = load(OUT/zone/"spec.json")["root"]
        settings += f'+DirectoriesToAlwaysCook=(Path="{root}")\n'
    config.write_text(settings,encoding="utf8")
    write(OUT/"zones.json", zones)
    old = (OUT/"imported.json").stat().st_mtime_ns if (OUT/"imported.json").exists() else 0
    host.run("import",[host.engine,host.project,"-run=pythonscript",f"-script={HERE/'ue_zone.py'}","-NoShaderCompile",*host.flags])
    if (OUT/"imported.json").stat().st_mtime_ns <= old:
        raise RuntimeError("Missing new Unreal import receipt")
    host.run("cook",[host.engine,host.project,"-run=cook","-targetplatform=Windows","-NoZenStore","-unversioned",*host.flags])
    # Unreal can finish successfully after silently substituting its checkerboard material.
    roots = tuple(load(OUT/zone/"spec.json")["root"]+"/" for zone in zones)
    with (baseline.OUT/"logs/cook.log").open(encoding="utf8", errors="replace") as log:
        for line in log:
            if "Failed to compile Material" in line and any(root in line for root in roots):
                raise RuntimeError(line.strip())
    for zone in zones:
        package(host,zone)
        release_duplicate_maps(zone)

if __name__ == "__main__":
    step = sys.argv[1]
    if "--worker" in sys.argv:
        worker(step.split("-"))
    else:
        (OUT/"logs").mkdir(exist_ok=True)
        baseline.__file__ = str(Path(__file__).resolve())
        with acceptance_session(), reserve("cook",timeout=120):
            baseline.monitored(step, OUT/"logs")
