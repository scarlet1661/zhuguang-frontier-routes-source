"""Re-open an unedited in-flight save from the full-capacity return. Use the actual cabin aisle."""
from flight_marker import Pilot, Cockpit, digest, OUT, ident, SLOT, open_save
from pathlib import Path
import sys

def run(version, name, order, fingerprint):
    src=OUT/'tests'/ident(order)/'underway-24.json'
    assert src.resolve()==src and digest(src)==fingerprint
    box=Cockpit(ident(version),ident(name),name,1080,10)
    dst=box.user/SLOT
    assert dst.resolve()==dst and dst.is_relative_to(OUT/'profiles'/name)
    dst.parent.mkdir(exist_ok=True,parents=True)
    with dst.open("xb") as stream:
        stream.write(src.read_bytes())
    assert digest(dst)==fingerprint
    box.deferred['restore.json']=dict(source=order,sha256=fingerprint)
    with box:
        t=Pilot(box)
        p=open_save(t)
        assert p["sit"] and p["data"]["order_key"]=="bulk" and p["credits"]==944 and sum(p["slot"])==24
        if not p["dock"] and not p["move"] and not p["docking"]:
            box.key("C")
        t.wait(lambda s:s["dock"]=="haven"and not s["docking"],"complete flight",115)
        t.pause(1.25)
        ref=t.mark("forward")
        assert ref["credits"]==944 and sum(ref["slot"])==24 and not ref["busy"]
        def inspect(k,y,p):
            t.face(y,p)
            t.pause(.25)
            z=t.mark(k)
            assert z["credits"]==944 and z["slot"]==ref["slot"] and not z["sit"]
            assert z["data"]["economy"]==ref["data"]["economy"]
        box.key('E')
        t.wait(lambda x:not x['sit'],'leave seat',5)
        t.pause(1.2)
        inspect("helm-return",178,-5)
        t.walk(134,-5)
        inspect("table-aft",-179,-4)
        t.walk(-201,4)
        inspect("hatch",179,-9)
        t.walk(-375,3)
        inspect("aft-door",179,-12)
        inspect("port",-105,-14)
        inspect("starboard",84,-16)
        t.walk(-612,15)
        inspect("toward-chair",0,-9)
        inspect("tool-rail",127,-7)
        inspect("inward",1,2)
        t.walk(-237,12)
        inspect("habitat",0,-7)
        t.walk(151,-2)
        inspect("fore",0,-7)
        t.walk(574,-53)
        t.sit()
        q=t.mark("back")
        assert q["sit"] and q["credits"]==944 and q["slot"]==ref["slot"]
        assert q["data"]["economy"]==ref["data"]["economy"]

if __name__=="__main__":
    if not __debug__:raise RuntimeError("Require checked run")
    run(*sys.argv[1:])
