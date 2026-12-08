"""Check the entry revision against exported G2/B5 corners and the selected ship."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import subprocess
import sys
import numpy as np

sys.dont_write_bytecode = True
from compare_crew import faces
from scope import ART, EV, HELM, PART, PACK as PREVIOUS, read, sha, write

R1 = "candidate-b5-r1-entry-stowage"
EVIDENCE = EV / "TL26Batch05EntryR1/independent/fbx-review.json"


def inventory():
    folder = ART / R1
    manifest = folder / "SHA256SUMS.txt"
    expected = {}
    for line in manifest.read_text(encoding="utf-8-sig").splitlines():
        digest, name = line.split(maxsplit=1)
        rel = Path(name)
        assert not rel.is_absolute() and ".." not in rel.parts and name not in expected
        assert sha(folder / name) == digest, name
        expected[name] = digest
    listed = {x.relative_to(folder).as_posix() for x in folder.rglob("*") if x.is_file() and x != manifest}
    assert expected.keys() == listed
    hand = read(ART / "handoff-b5-r1-entry-stowage.json")
    assert len(listed) + 1 == hand["deliver"]["files"] and not any(hand["flags"].values())
    assert sha(manifest) == hand["deliver"]["sha256sums"]
    spec = read(folder / "data/replacement.json")
    [replacement] = spec["replace"]
    assert not spec["add"] and replacement["part"] == PART and expected[replacement["candidate"]["file"]] == replacement["candidate"]["sha256"]
    assert {f for f in listed if f.lower().endswith(".fbx")} == {replacement["candidate"]["file"]}
    repo = Path(subprocess.check_output(["git", "-C", str(ART), "rev-parse", "--show-toplevel"], encoding="utf-8").strip())
    git = lambda *args: subprocess.check_output(["git","-c","core.quotepath=false","-C",str(repo),*args],encoding="utf-8").strip()
    commit = git("rev-parse","--verify","026651b5^{commit}")
    changed = git("diff-tree","--no-commit-id","--name-only","-r",commit).splitlines()
    outside_art = [p for p in changed if not Path(p).is_relative_to(ART.relative_to(repo))]
    assert outside_art == ["Starship-Interior/docs/并行开发.md"], outside_art
    return {"commit":commit,"changedCommitFiles":len(changed),"sharedLogInCommit":outside_art,"packageEntries":len(expected),
            "manifestSha256":sha(manifest),"handoffSha256":sha(ART/"handoff-b5-r1-entry-stowage.json"),
            "fbxSha256":expected[replacement["candidate"]["file"]],"authorFlags":hand["flags"]}


def actual_pieces(pack, keys):
    # Join source names to the FBX by position, never by author polygon index.
    # Winding/normal/UV identity below uses raw oriented FBX faces; this join only names them.
    with np.load(ART / pack / "data/pieces.npz",allow_pickle=False) as source:
        sizes = source["n"]; offsets=np.r_[0,np.cumsum(sizes)]; pts=source["pts"]
        members = np.flatnonzero(source["part"]==PART)
        names, zones = source["piece"][members], source["zone"][members]
        expected = [pts[offsets[i]:offsets[i+1]] for i in members]
    centre = np.asarray([p.mean(0) for p in expected])
    length = sizes[members]
    p0_zones=read(ART/"staging-p0/data/swatches.json")["zones"]
    byname = defaultdict(Counter); zone_counts=defaultdict(Counter); uvfaces=defaultdict(list)
    new_colours = Counter(); unused=set(range(len(expected))); worst=0.
    for k,number in keys.items():
        assert number==1
        face = np.frombuffer(k[1],dtype=np.float64).reshape(k[0],10)
        ue = face[:,:3]*[1,-1,1]
        indices=np.flatnonzero((length==k[0]) & (np.abs(centre-ue.mean(0))<.001).all(axis=1))
        matches=[]
        for idx in indices:
            if idx not in unused:
                continue
            distances=np.abs(ue[:,None,:]-expected[idx][None,:,:]).max(axis=2)
            error=max(distances.min(axis=1).max(),distances.min(axis=0).max())
            if error<.001: matches.append((int(idx),float(error)))
        assert len(matches)==1, (k[0],ue.mean(0),matches)
        i,error=matches[0]; unused.remove(i); worst=max(worst,error)
        name=str(names[i]);zone=str(zones[i]);byname[name][k]+=1
        if name.startswith(("suit_", "tool_")):
            actual_cells=np.floor(8*face[:,6:8]).astype(int)
            expected_cell=np.floor(8*np.asarray(p0_zones[zone]["uv"])).astype(int)
            assert (actual_cells==expected_cell).all(), (name,zone,actual_cells)
            zone_counts[name][zone]+=1;uvfaces[name].append(ue);new_colours[zone]+=1
    assert not unused
    return byname,zone_counts,uvfaces,worst


def count_polys(a,b):
    return (a & b).total()


def run():
    result= {"inventory":inventory()}
    f=lambda pack: ART/pack/"fbx"/(PART+".fbx")
    g2=faces(f(HELM)); b5=faces(f(PREVIOUS)); r1=faces(f(R1))
    assert g2[0]==b5[0]==r1[0]
    assert r1[0]["slot"]=="MI_TL26_Surface" and r1[0]["uvLayers"]==["UVMap","UV1"]
    retained=count_polys(g2[1],r1[1]); removed=(g2[1]-r1[1]).total()
    assert retained==1219 and removed==10
    added = r1[2]-g2[2]
    assert added.total()==1805 and sum((k[0]-2)*n for k,n in r1[2].items())==5181
    selection=read(EV/"TL26Batch04RampLips/selection.json"); before=selection["after"]
    assert len(before)==49
    inherited={part:row["sha256"] for part,row in before.items() if part!=PART}
    for part,digest in inherited.items():
        assert sha(ART/before[part]["file"])==digest,part
    collision=ART/"candidate-b3-g2-glovebox-a/data/collision-proposal.json"
    assert sha(collision)==selection["collisionSHA256"]
    col=read(collision); assert col["counts"]["total"]==86
    boxes={b["name"]:(np.array(b["min"]),np.array(b["max"])) for b in col["furniture"] if b["name"] in ("suit_locker","tool_rack")}
    inside=Counter(); max_outside=0.
    for key,num in added.items():
        pts=np.frombuffer(key[1],dtype=np.float64).reshape(-1,3)*[1,-1,1]
        deviations={name:max(0.,float((lo-pts.min(0)).max()),float((pts.max(0)-hi).max())) for name,(lo,hi) in boxes.items()}
        owners=[name for name,dist in deviations.items() if dist<.001]
        assert len(owners)==1, deviations
        inside[owners[0]]+=num; max_outside=max(max_outside,deviations[owners[0]])
    assert inside=={"suit_locker":1203,"tool_rack":602}
    result["g2"]={"fbxSha256":sha(f(HELM)),"setup":r1[0],"orientedPolygonsWithIdenticalPositionsNormalsAndBothUVs":retained,
                  "removedOldBoxFaces":removed,"newFacesInsideBoxes":dict(inside),"maxExportRoundingOutsideCm":max_outside,
                  "collisionSha256":sha(collision),"collisionBoxes":col["counts"]["total"],
                  "other48SelectedSourceMeshesSha256":inherited}
    old_l,old_z,old_ue,e0=actual_pieces(PREVIOUS,b5[1])
    new_l,new_z,new_ue,e1=actual_pieces(R1,r1[1])
    def position_chg(label):
        def vertices(face_counter):
            out=Counter()
            for k,n in face_counter.items():
                p=np.frombuffer(k[1],dtype=np.float64).reshape(-1,10)[:,:3]
                out[min(np.ascontiguousarray(np.roll(p,-i,axis=0)).tobytes() for i in range(len(p)))]+=n
            return out
        return (vertices(new_l[label])-vertices(old_l[label])).total()
    all_labels=new_l.keys()|old_l.keys()
    mesh_delta={label:position_chg(label) for label in all_labels if label in old_l and label in new_l and position_chg(label)}
    assert mesh_delta=={"tool_hammer_head":21,"tool_scoop_blade":110}
    assert count_polys(b5[2],r1[2])==r1[2].total()-sum(mesh_delta.values())
    details={}
    for name in ["tool_hammer_head","tool_scoop_blade"]:
        details[name]={"oldXYZCm":np.ptp(np.vstack(old_ue[name]),axis=0).round(4).tolist(),"newXYZCm":np.ptp(np.vstack(new_ue[name]),axis=0).round(4).tolist()}
    assert set(new_z["suit_locker_cradle_latch"])=={"ring"}
    assert set(new_z["suit_locker_cradle_latch_paddle"])=={"rail"}
    rack={name for name in new_z if name.startswith("tool_rack_") and "console" in old_z[name]}
    assert all("liner" in new_z[name] and "console" not in new_z[name] for name in rack)
    result["againstPreviousB5"]={"fbxSha256":sha(f(PREVIOUS)),"polygons":r1[1].total(),"positionWindingUnchanged":count_polys(b5[2],r1[2]),
             "allCornerAttributesUnchanged":count_polys(b5[1],r1[1]),"positionChangedByComponent":mesh_delta,
             "dimensionsFromFbx":details,"labelJoinMaxErrorCm":max(e0,e1),"rackConsoleToLinerGroups":sorted(rack),
             "keeperSwatchCounts":{k:dict(v) for k,v in new_z.items() if k.startswith("suit_locker_cradle_latch")},
             "staticAssetOnly":True}
    EVIDENCE.parent.mkdir(parents=True,exist_ok=True);write(EVIDENCE,result);print(EVIDENCE)

if __name__=="__main__":
    run()

