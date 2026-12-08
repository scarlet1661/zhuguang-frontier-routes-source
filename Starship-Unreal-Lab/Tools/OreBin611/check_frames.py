"""The three visible roofs change together, with fixed camera and original queries."""
import re

STATES = ("berth-wide-before", "berth-wide-after")


def metrics(report):
    assert report["passed"] and report["oreBin611"] and report["normalEntry"] and report["arrived"]
    assert report["checks"]["threeVisibleSkinsAndOriginalQueries"] and report["checks"]["sameRouteArrived"]
    assert not report["personalSaveAccessed"]
    assert [part["id"] for part in report["parts"]] == [f"belt_mine/{i:03}" for i in (10, 11, 12)]
    for part in report["parts"]:
        for key, folder in (("query","Placed"), ("before","Finish563/Meshes"), ("after","OreBin611/Meshes")):
            assert part[key] == f"/Game/World428/{folder}/SM_W04_Mine_OreBin.SM_W04_Mine_OreBin"
    before, after = report["samples"]
    assert [(s["file"], s["after"]) for s in (before,after)] == [
        (STATES[0]+".png",False), (STATES[1]+".png",True)]
    for key in ("camera","rotation","siteRoot","fov","exposure","state"):
        assert before[key] == after[key], key
    assert after["external"] and after["orbitManuallyTurned"] and after["fov"] == 52
    eye = [float(n) for n in re.findall(r"=([-\d.]+)", after["siteCameraCm"])]
    assert len(eye) == 3 and all(abs(a-b)<2 for a,b in zip(eye,(10982.37,-10982.37,3943.83)))
    assert after["exposure"] == {"method":0,"min":1,"max":1,"bias":1}
