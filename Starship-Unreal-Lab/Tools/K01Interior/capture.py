"""Capture and validate the isolated R34 programme with a fixed set of compartment containers."""
import sys
import tempfile
import os
from verify_interior_pack import verify
from pathlib import Path
from build import LAB, OUT, CLIENT
from cook import baseline, PACKS, R34, load, write, digest, reserve, acceptance_session
import r8_capture as camera

EVIDENCE = LAB/"Automation/Evidence"
RELEASE = EVIDENCE/"IntegratedDeparture/normal-r34"
CONTENT = "WayfarerCandidate/Content/"
FLIGHT = CONTENT+"Vessels/K01/flightdeck.json"
SURVEY = EVIDENCE/"ShipInteriorSurvey1209"
EXTRA = {
    "aft-ceiling": ([-789,0,160],[-899,0,246],84),
    "aft-door": ([-926,16,162],[-739,153,132],78),
    "aft-tool": ([-806,58,162],[-963,132,130],66),
    "hold-letter": ([-477,184,159],[-585,224,23.7],26),
    "hold-walk": ([-539,0,162],[-655,0,2.5],26),
    "hold-return": ([-711,0,162],[-655,0,2.5],26),
    "hold-service": ([-687,192,162],[-585,224,23.7],26),
    "aft-wide": ([-753,0,162],[-964,0,134],94),
    "aft-valve": ([-796,107,157],[-745,154,171],37),
    "aft-shoes": ([-864,90,66],[-913,206,8],55),
    "aft-clamp": ([-802,0,161],[-917,49,232],39),
    "aft-hanger": ([-836,120,171],[-916,167,239],42),
    "aft-rib": ([-862,138,171],[-800,171,241],51),
    "aft-sole-port": ([-789,-84,158],[-892,-192,14],72),
    "aft-sole-port-rear": ([-913,-131,37],[-913,-204,9],60),
    "aft-sole-port-front": ([-805,-121,36],[-805,-204,9],62),
    "aft-sole-port-pump": ([-858,-86,48],[-858,-202,22],83),
    "aft-sole-stbd": ([-789,84,158],[-892,192,14],72),
    "hab-exit": ([8,0,161],[-272,8,147],103),
    "hab-cove": ([47,81,162],[243,225,238],77),
    "aft-from-hold": ([-682,0,162],[-911,0,141],76),
    "aft-left": ([-812,-52,156],[-912,-200,128],85),
    "aft-low": ([-823,35,135],[-906,210,25],62),
    "aft-gland": ([-812,80,160],[-866,219,203],65),
    "aft-bottle": ([-842,135,159],[-739,154,152],48),
    "aft-overhead": ([-792,5,162],[-922,85,229],78),
    "airlock-side": ([55,410,165],[-95,520,120],90),
    "airlock-in": ([0,176,160],[0,538,145],84),
    "airlock-back": ([0,470,160],[0,180,140],80),
}
def lamp(p, direction, cd, radius, width):
    return dict(centre=p,direction=direction,rgb=[1,.925,.815],cd=cd,radius=radius,width=width,height=9)

def mount(root,zone,anchor,optics=None):
    # Reuse the previous private build for unchanged zones, including its verified containers.
    if OUT.name in ("K01Interior1031","K01Interior1032") and zone in ("M02R2","C02","H03R2"):
        source=OUT.with_name("K01Interior1030")/zone
        (OUT/zone/"pack").mkdir(exist_ok=True,parents=True)
        files=["spec.json","cooked.json"]+["pack/"+p for p in load(source/"cooked.json")["files"]]
        for rel in files:
            dst=OUT/zone/rel
            if not dst.exists():os.link(source/rel,dst)
            if digest(dst)!=digest(source/rel):raise ValueError("Unexpected base "+zone+"/"+rel)
    spec = load(OUT/zone/"spec.json")
    push_keys={'RouteMinus','RoutePage','RoutePlus','BerthMinus','BerthPlus'}
    uses=push_keys.intersection(m['name'] for m in spec['modules'])
    if uses and ('73D74B' in zone)!=(CLIENT.name in ('client1077','client1081','client1084','client1086')):
        raise ValueError('Cabin switch direction must match the client')
    if uses and (uses!=push_keys or CLIENT.name not in ('client1074','client1076','client1077','client1081','client1084','client1086')):
        raise ValueError('Five active panel keys require the matching switch controller')
    if 'part_00180' in spec.get('retire',[]):
        if CLIENT.name not in ('client1042','client1043','client1046','client1048','client1049','client1051b','client1055','client1055b','client1056','client1059','client1060','client1074','client1076','client1077','client1081','client1084','client1086'):raise ValueError("Retained table requires the slot-aware private client")
        if spec.get('pleatResponse') and CLIENT.name not in ('client1049','client1051b','client1055','client1055b','client1056','client1059','client1060','client1074','client1076','client1077','client1081','client1084','client1086'):raise ValueError('Pleats require rate telemetry')
        if spec.get('hemTorsion') and CLIENT.name not in ('client1055','client1055b','client1056','client1059','client1060','client1074','client1076','client1077','client1081','client1084','client1086'):raise ValueError('Torsion requires an angular response for the free hem')
        if spec.get('warpConstraint') and CLIENT.name not in ('client1055b','client1056','client1059','client1060','client1074','client1076','client1077','client1081','client1084','client1086'):raise ValueError('Warp-constrained hem requires the corrected initial state')
        restored={r['name']:r['triangles'] for r in spec['modules'] if r['name'].startswith('DiningFactory')}
        chair='48B3R50A' in zone
        assert chair==('seatLibraries' in spec)
        if chair:assert spec['seatLibraries']==load(OUT/zone/'changes.json')['seatLibraries']
        expected=[80,592,3392,16626,1064,864,1500] if chair else [80,592,2912,3646,1064,864,716]
        assert ('53B54A' in zone)==('underFrame' in spec)
        if 'underFrame' in spec:
            assert chair and spec['underFrame']==load(OUT/zone/'changes.json')['underFrame']
            expected=[80,592,7288,16626,1064,472,3816]
        assert [restored['DiningFactory%d'%i] for i in range(7)]==expected
    record = load(OUT/zone/"cooked.json")
    name,num = PACKS[zone[0]]
    files = {CONTENT+"Paks/"+f"K01{name}Native_{num}_P."+ext for ext in ("pak","utoc","ucas")}
    if files != {CONTENT+"Paks/"+n for n in record["files"]}:
        raise ValueError(zone)
    payload = {}
    for key in files:
        src = OUT/zone/"pack"/Path(key).name
        payload[key] = record["files"][src.name]
        os.link(src, root/key)
    lights = []
    if zone.startswith("H"):
        lights = [lamp([233,249,200],[0,-.34,-1],1.7,160,78) if zone.startswith(("H02","H03","H05","H06","H07","H08")) else lamp([233,262,205],[0,-.15,-1],3.7,155,68)]
        if zone.startswith(("H02","H03","H05","H06","H07","H08")):
            for y in (-132,132):
                lights.append(lamp([-126,y,175],[-.92,0,-.49],.56 if y<0 and zone.startswith("H08R3") else 1.3,225,84))
            lights.append(lamp([206,160,218],[0,.4,1],.6,175,120))
        if zone.startswith(("H03","H05","H06","H07","H08")):
            lights[0]=lamp([204,281,171],[0,-.48,-1],1.32,163,100)
            lights.extend([lamp([221,-215,205],[0,-1,-.45],.86,154,106),
                           lamp([-68,-145,228],[0,-1,-.15],.63,143,90),
                           lamp([219,175,205],[0,1,-.28],.63,158,96)])
        if zone.startswith(('H03R2','H05','H06','H07','H08')):
            lights += [lamp([302,-223,154],[0,-1,-.08],.54,143,68),
                       lamp([140,-219,177],[-.68,-.68,.47],.92,149,66),
                       lamp([197,202,184],[0,1,-.15],.75,139,96)]
        lights.extend(lamp([x,0,226],[0,0,1],.42,168,108) for x in (-100,187,461))
    if zone.startswith("H08R3"):
        if os.getenv("K01_CABINET")!="1":raise ValueError("H08R3 needs the 1035 door-light controller")
        def internal(idx,p,d,cd,radius,width,color):
            return dict(lamp(p,d,cd,radius,width),caseDoor=idx,rgb=color)
        lights += [internal(1,[-129.9,-223,62],[.84,-.21,-.68],.18,61,7,[1,.785,.54]),
                   internal(3,[-28,-211.3,86.72],[0,-1,-.83],.77,106,24,[1,.92,.8])]
        for idx,x in [(4,-102.65),(5,-27.35)]:
            lights.append(internal(idx,[x,-228.68,206.21],[0,-.71,-1],.132,52,41,[1,.9,.76]))
        if zone.startswith("H08R3DHab14"):
            for unit in lights:
                pos=unit['centre']
                if pos[2]==226 and pos[1]==0:
                    unit.update(cd=.76,width=133,radius=178,rgb=[.89,.943,1.0])
                if pos==[221,-215,205]:
                    unit.update(cd=1.06,width=123,rgb=[1,.864,.686])
                if pos==[204,281,171]:
                    unit.update(cd=1.10,width=114)
            lights += [lamp([271,148,98],[.1,.98,-.79],.76,183,100),
                       lamp([-88,145,180],[-1,.36,-.24],.81,166,89)]
            if zone=='H08R3DHab14F' or zone.startswith('H08R3DHab14F18'):
                lights.append(lamp([232,195,68],[0,1,-.12],.56,153,80))
            if zone.startswith('H08R3DHab14F18'):
                for unit in lights:
                    if unit['centre']==[204,281,171]:
                        unit.update(centre=[208,283,173],direction=[0,-.54,-1],rgb=[1,.82,.62],cd=1.23,width=104)
                    if unit['centre']==[-88,145,180]:
                        unit.update(cd=.62,centre=[-80,159,190],width=126)
                lights += [lamp([367,-151,207],[1,-.25,-.47],.36,156,98),
                           lamp([320,113,185],[1,.38,-.41],.89,190,102),
                           lamp([-102,248,207],[-.35,.79,-.61],.66,183,91),
                           lamp([-106,171,84],[-.6,.8,-.25],.46,195,76),
                           lamp([58,193,93],[.1,1,-.38],.71,177,127)]
    elif zone.startswith("H08R"):
        lights += [lamp([-129.9,-223,62],[.84,-.21,-.68],.14,63,7),
                   lamp([-28,-211.3,86.72],[0,-1,-.61],.59,115,26)]
    if zone.startswith("C"):
        lights=[lamp([x,side*47,210],[0,side,-.62],2.3,271,105) for x in (-376,-612) for side in (-1,1)]
    if zone.startswith("M"):
        lights = [lamp([-866,0,222],[0,0,1],.36,138,86)]
        if zone != "M01":
            lights += [lamp([-892,0,206],[-1,0,-.21],1.6,154,104),
                       lamp([-809,132,196],[.83,.28,-.7],1.2,149,52)]
            for sign in (-1,1):
                lights += [lamp([-887,sign*114,172],[-.75,sign*.56,-.4],1.95,157,58),
                           lamp([-860,sign*145,202],[0,sign*.8,.38],.85,110,94)]
                if zone.startswith("M02R"):
                    lights.append(lamp([-863,sign*155,50],[0,sign*.86,-.71],.18 if sign<0 else .77,108,106))
    if zone.startswith('H08R3DHab14F18K19') and os.getenv('K01_LIGHTLAB')=='1':
        from lighting1039 import tune
        tune(lights,os.environ['K01_LIGHT_PROFILE'])
    key = CONTENT+"Vessels/K01/interior-"+name.lower()+".json"
    pack_options={}
    if any(row['name']=='BoardingFrame81' for row in spec['modules']):
        assert CLIENT.name in ('client1081','client1084','client1086')
        pack_options['insetLeaves81']=True
        if 'part_01097' in spec['retire']:
            assert CLIENT.name in ('client1084','client1086') and 'part_01108' in spec['retire']
            pack_options['throughPort84']=True
    if 'seatLibraries' in spec and CLIENT.name in ('client1051b','client1055','client1055b','client1056','client1059','client1060','client1074','client1076','client1077','client1081','client1084','client1086'):
        from chair1051 import motion
        pack_options['chairMotion']=motion(OUT/zone)
    if optics is None:
        default_return='wall64b' if spec['root']+'/MI_Prism1064' in spec['materials'].values() else 'E'
        if spec['root']+'/MI_Reeded1065' in spec['materials'].values():
            default_return='entry65'
        optics='control' if os.getenv('K01_OPTICS_CONTROL')=='1' else os.getenv('K01_DIFFUSE_RETURN',default_return)
    if CLIENT.name in ('client1060','client1074','client1076','client1077','client1081','client1084','client1086') and any(m['name']=='Downlight' for m in spec['modules']) and optics!='control':
        pack_options['recessedDownlight']=True
        wall_return=optics in ('wall64','wall64b','entry65','entry69','deck70','cove75','cove75b','cove75c','cove75d','cove82a','cove82b','cove82c','cove82d','cove82e','cove82f','cove82g')
        bounce_profile='E' if wall_return else optics
        if bounce_profile!='beam':
            # Diffuse return from the deck below the fixture and from the pale drainboard.
            # The game uses dynamic lights. These broad surfaces contribute diffuse light only.
            deck_cd,counter_cd={'A':(.52,.24),'B':(1.10,.50),'C':(1.10,.50),'D':(1.10,.50),'E':(1.10,.50),'F':(1.10,.50)}[bounce_profile]
            for centre,width,height,cd,rgb in [
                ([100,-140,7],108,112,deck_cd,[.82,.85,.85]),
                ([-53,-247,109.2],114,68,counter_cd,[.91,.87,.77]),
            ]:
                shadow = bounce_profile in ('A','B','C') or (bounce_profile=='E' and centre[2]==7) or (bounce_profile=='F' and centre[2]!=7)
                radius=300 if optics=='deck70' and centre[2]==7 else 480
                lights.append(dict(centre=centre,direction=[0,0,1],width=width,height=height,
                                   rgb=rgb,cd=cd,radius=radius,surfaceResponse=0,bounce=0,occlude=int(shadow)))
            if bounce_profile in ('C','D','E','F'):
                # The inner diffuser scatters a small fraction sideways into the optic cup.
                lights.append(dict(centre=[100,-140,253.95],direction=[0,0,-1],width=5.2,height=5.2,
                                   rgb=[1,.91,.79],cd=.024,radius=10,surfaceResponse=.36,bounce=0,occlude=1))
            if wall_return:
                # Soft spill from the light-coloured galley wall and upper cabinet fronts.
                # Illuminate the room-facing trim from below without moving the key light.
                lights.append(dict(centre=[18,-202,173],direction=[.24,.85,.47],
                                   width=110,height=59,rgb=[.89,.87,.78],
                                   cd=.52 if optics=='wall64' else 1.10,radius=248,
                                   surfaceResponse=0,bounce=0,occlude=1))
            if optics=='entry65':
                lights.append(dict(centre=[5,242,8],direction=[0,0,1],width=90,height=64,
                                   rgb=[.84,.87,.85],cd=1.15,radius=335,
                                   surfaceResponse=0,bounce=0,occlude=1))
            elif optics in ('entry69','deck70','cove75','cove75b','cove75c','cove75d','cove82a','cove82b','cove82c','cove82d','cove82e','cove82f','cove82g'):
                # Redirect the existing return from the illuminated upper door face into the recess.
                lights.append(dict(centre=[0,305,181],direction=[0,-.34,.94],width=104,height=48,
                                   rgb=[.84,.87,.85],cd=1.15,radius=186,
                                   surfaceResponse=0,bounce=0,occlude=1))
                if optics.startswith('cove75'):
                    from bounce1075 import shape
                    shape(lights,optics)
                elif optics.startswith('cove82'):
                    from bounce1082 import tune
                    tune(lights,optics)
    write(root/key, {"schema":"k01-interior-pack/1","id":zone,"anchorOrigin":anchor,**pack_options,
                     "modules":spec["modules"],"lamps":lights,**({"retire":spec["retire"]} if spec.get("retire") else {})})
    payload[key] = digest(root/key)
    return payload

def worker(step):
    zones = step.split("-")[1:]
    # Archived diagnostic tags select the same lighting even when launched without overrides.
    optics={'field82base':'cove75c','field82c':'cove82c','field82b':'cove82b','field82a':'cove82a','return75base':'entry69','return75a':'cove75','return75b':'cove75b','return75c':'cove75c','return75d':'cove75d','tour20D61':'C','tour20D61e':'E','lamp60control':'control','lamp60':'beam','spill61off':'beam',
            'lamp61a':'A','lamp61b':'B','lamp61c':'C','spill61c':'C',
              'lamp61d':'D','spill61d':'D','lamp61e':'E','spill61e':'E','spill61f':'F',
              'optic64base':'E','optic64shell':'E','optic64wall':'wall64','optic64wallb':'wall64b',
              'strip65':'wall64b','strip65bounce':'entry65','galley66':'wall64b',
              'spill65base':'wall64b','spill65trial':'entry65','alcove69':'entry65',
              'alcove69return':'entry69','spill70base':'entry69','spill70trial':'deck70'}.get(step.split('-',1)[0])

    if not zones or len(set(z[0] for z in zones)) != len(zones):
        raise ValueError("Choose one revision per compartment")
    if "H01" in zones:
        raise ValueError("H01 includes moving door equipment. Use the separated H02 fixed build.")
    reference = load(RELEASE/"static.json")
    installed = load(RELEASE/"installed.json")
    stage = Path(reference["root"])
    keys = [baseline.EXE,FLIGHT] + [k for k in reference["hashes"] if "K01HelmNative_999_P." in k]
    if len(keys)!=5 or any(digest(Path(installed["target"])/k)!=installed["hashes"][k] for k in keys):
        raise ValueError("Desktop R34 changed")
    camera.OUT = OUT
    camera.JOINTS.update({k:(v["eye"],v["aim"],v["fov"]) for k,v in load(SURVEY/"cameras.json")["frames"].items()})
    camera.JOINTS.update(EXTRA)
    names = list(load(SURVEY/"cameras.json")["frames"])+list(EXTRA)
    if step.startswith("installedfit"):
        names = ["aft-sole-port-rear","aft-sole-port-front","aft-sole-port-pump","aft-sole-port","aft-850-port","aft-800-look-aft","aft-850-starboard","hab-fwd-look-aft","hab-250-starboard","hold-entry-look-aft","pilot-workspace-clean"]
    if step.startswith("recheck"):
        names = ["aft-sole-port-rear","aft-sole-port-front","aft-sole-port-pump","hab-exit","hab-aft-look-fwd","hab-fwd-look-aft","hab-250-starboard","hab-ceiling","hab-80-starboard","airlock-in","hab-cove"]
    if step.startswith("finished"):
        names = ["hab-exit","hab-aft-look-fwd","hab-fwd-look-aft","hab-250-starboard","hab-ceiling"]
    if step.startswith("tuned"):
        names = ["hab-250-starboard","hab-ceiling","hab-80-starboard","hab-fwd-look-aft","hab-aft-look-fwd","hab-cove","hab-exit","aft-sole-port","aft-850-port"]
    if step.startswith("paired"):
        names = [k for k in names if k.startswith('hab-') or k in ('aft-hanger','aft-rib','aft-sole-port','aft-sole-stbd','airlock-in','aft-850-starboard','hold-entry-look-aft')]
    if step.startswith("final"):
        names = [k for k in names if k.startswith("aft")]
    if step.startswith("second"):
        names = [k for k in names if k.startswith("aft") or k=="hold-service"]
    if step.startswith("detail"):
        names = [k for k in EXTRA if k not in ("airlock-in","airlock-back","aft-tool","aft-door","aft-ceiling")]
    if OUT.name=="K01Interior1032":
        from round1032 import plan
        names=plan(step,names,camera,OUT)
    if OUT.name=="K01Interior1031":
        from round1031 import plan
        names=plan(step,names,camera,OUT)
    if OUT.name=="K01Interior1030":
        from round1030 import plan
        names=plan(step,names,camera,OUT)
    def verified(exe,height,views,port):
        root = camera.helm.CLIENT
        expected = {k:reference["hashes"][k] for k in keys}
        expected[baseline.EXE] = build["sha256"]
        for zone in zones:
            expected.update(mount(root,zone,load(root/FLIGHT)["anchorOrigin"],optics))
        before = {k:digest(root/k) for k in expected}
        if before != expected:
            raise ValueError("Unexpected mounted bytes before startup")
        original(exe,height,views,port)
        after = {k:digest(root/k) for k in expected}
        dest = OUT/step/port/str(height)
        report = load(dest/"phase-108.json")["presentationMetrics"]
        packs = report.get("interiorPacks",[])
        actual = {pack["id"]:pack["mountedModules"] for pack in packs if pack["mounted"] and not pack["missingAssets"]}
        requested = {z:load(OUT/z/"cooked.json")["modules"] for z in zones}
        write(dest/"mounted.json",dict(before=before,after=after,requested=requested,observed=actual))
        audit = verify(OUT,step,RELEASE,zones=zones,port=port,height=height,staged_root=root,client_build=CLIENT/"build.json")
        write(dest/"verified.json",audit)
        if not audit["passed"]:
            raise ValueError(audit["errors"])
        if after != before or actual != requested or len(packs)!=len(zones) or report["modules"]!=58:
            raise ValueError((actual,requested,report.get("missing")))
    original = camera.helm.observe
    camera.helm.observe = verified
    build = load(CLIENT/"build.json")
    exe = CLIENT/build["binary"]
    program = dict(exe=str(exe), hashes={baseline.EXE:build["sha256"]})
    if (OUT/step/"haven/1080/player-camera.json").exists():
        raise FileExistsError("Preserve existing capture. Supply a new take name for changed packs or lamps.")
    camera.photograph(reference,R34,"haven",1080,names,OUT/step,base_program=program)
    if any(digest(Path(installed["target"])/k)!=installed["hashes"][k] for k in keys):
        raise ValueError("R34 file verification failed after capture")

if __name__ == "__main__":
    step = sys.argv[1]
    if "--worker" in sys.argv:
        worker(step)
    else:
        (OUT/"logs").mkdir(exist_ok=True)
        baseline.__file__ = str(Path(__file__).resolve())
        with acceptance_session(), reserve("cook",timeout=120):
            baseline.monitored(step, OUT/"logs")
