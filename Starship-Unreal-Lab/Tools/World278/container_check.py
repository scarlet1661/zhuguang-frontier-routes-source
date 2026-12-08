"""Read the TOC of the actual archive, not merely loose Saved/Cooked assets."""
import csv, ctypes, re, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode=True
from shipping import OUT, LAB, paths, base, read, write, sha, guard

def list_container(archive, label):
    toc=archive/"WayfarerCandidate/Content/Paks/WayfarerCandidate-Windows.utoc"
    payload=toc.with_suffix(".ucas")
    dest=OUT/(label+"-toc.csv")
    with (OUT/(label+"-list.log")).open("wb") as log:
        subprocess.run([str(base.ENGINE/"Binaries/Win64/UnrealPak.exe"),"-ListContainer="+str(toc),
            "-Csv="+str(dest),"-abslog="+str(OUT/(label+"-unrealpak.log")),
            "-unattended","-nosplash","-nosound","-notraceserver","-nocrashdialog"],
            cwd=OUT,creationflags=subprocess.CREATE_NO_WINDOW,stdout=log,stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,timeout=120,check=True)
    raw=dest.read_bytes()
    enc="utf-16" if raw[:2] in (b"\xff\xfe",b"\xfe\xff") else "utf-8-sig"
    rows=list(csv.DictReader(raw.decode(enc).splitlines(),skipinitialspace=True))
    assert rows and "Filename" in rows[0] and "ChunkType" in rows[0]
    return toc,payload,rows

def archived_config(root,label):
    pak=root/"WayfarerCandidate/Content/Paks/WayfarerCandidate-Windows.pak"
    dest=OUT/("config-"+label);dest.mkdir(exist_ok=True)
    with (OUT/(label+"-config-list.log")).open("wb") as log:
        subprocess.run([str(base.ENGINE/"Binaries/Win64/UnrealPak.exe"),str(pak),"-Extract",str(dest),
            "-Filter=*WayfarerCandidate/Config/DefaultGame.ini","-abslog="+str(OUT/(label+"-extract.log")),
            "-unattended","-NoCrashDialog","-notraceserver"],cwd=OUT,timeout=120,check=True,
            stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    files=list(dest.rglob("DefaultGame.ini"));assert len(files)==1,(label,"missing or ambiguous project config")
    data=files[0].read_bytes();cfg=data.decode("utf-16" if data[:2] in (b"\xff\xfe",b"\xfe\xff") else "utf-8-sig")
    result={};section=""
    for line in cfg.splitlines():
        line=line.strip()
        if line.startswith("["):section=line.lower()
        elif "=" in line and section in ("[wayfarerflightexperience]","[wayfarerflightvisuals]"):
            key,value=line.split("=",1);result[key.strip()]=value.strip()
    assert result["Enabled"].lower()=="true" and result["Quality"]=="2"
    assert all(result[k].lower()=="true" for k in ("ChaseCamera","ContinuousRoutes"))
    assert (result.get("WorldReferences","false").lower()=="true")==(label in ("278","279"))
    assert (result.get("InertialStars","false").lower()=="true")==(label=="279")
    return dict(sha256=sha(files[0]),flags=result)

def main():
    assert guard.normal_token(guard.kernel.GetCurrentProcess())
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    h,c=paths();static=read(OUT/"static.json")
    assert static["passed"] and static["root"]==str(c/"Windows")
    refs=read(OUT/"plan.json")["acceptedAssets"]
    found={}; payload_sizes={};configs={};flightFx={}
    for label,root in (("275",LAB/"Builds/Wayfarer-Playable-275/Windows"),("278",c/"Windows")):
        toc,payload,rows=list_container(root,label);configs[label]=archived_config(root,label)
        if label=="278":
            for p in (payload,toc):assert sha(p)==static["hashes"][p.relative_to(root).as_posix()]
        indexed={}
        for row in rows:
            name=row["Filename"].replace("\\","/").lower().strip()
            if name in indexed:continue
            indexed[name]=row
        flightFx[label]={}
        for folder,names in (("Materials",("M_FX_Ring","M_FX_Motes","M_FX_Sheath","M_FX_Streak","M_FX_Exit","M_FX_Interrupt")),
                             ("Meshes",("SM_FX_ChargeRing","SM_FX_ChargeMotes","SM_FX_QuantumSheath","SM_FX_CruiseStreaks","SM_FX_BurstCard"))):
            for name in names:
                suffix=("/WayfarerCandidate/Content/Flight237/"+folder+"/"+name+".uasset").lower()
                matches=[v for k,v in indexed.items() if k.endswith(suffix)]
                assert len(matches)==1 and int(matches[0]["Size"])>0,name
                flightFx[label][name]=matches[0]["Hash"]
        picked={}
        for rel in refs:
            name="/wayfarercandidate/"+rel.lower()
            matches=[v for k,v in indexed.items() if k.endswith(name)]
            if label=="275":
                assert not matches,"Old package already contains "+rel
                continue
            assert len(matches)==1,(rel,len(matches))
            item=matches[0]
            assert int(item["Size"])>0 and int(item["CompressedSize"])>0
            assert 0<=int(item["OffsetInPartition"])<payload.stat().st_size
            assert re.fullmatch(r"0x[0-9a-fA-F]+",item["Hash"]) and int(item["Hash"],16)!=0
            chunks=[v for v in rows if v["PackageId"]==item["PackageId"]]
            assert item["ChunkType"]=="ExportBundleData" and all(v["DeliveryType"]=="Installed" for v in chunks)
            if "/Textures/" in rel:
                # An export bundle alone may merely contain a tiny Texture2D
                # header. Accept inline mips or bulk chunks, but require real payload.
                assert sum(int(v["Size"]) for v in chunks)>65536,("texture metadata only",rel)
            picked[rel]=[dict(filename=v["Filename"],type=v["ChunkType"],size=int(v["Size"]),compressed=int(v["CompressedSize"]),hash=v["Hash"]) for v in chunks]
        found[label]=picked;payload_sizes[label]=payload.stat().st_size
    write(OUT/"container-review.json",dict(verified=True,archivedAssets=found["278"],oldMatches=len(found["275"]),
        archiveBytes=payload_sizes,configFromPak=configs,existingFlightEffects=flightFx,
        textureInclusion="through material dependencies",gpuVerified=False))
    print("Archived material and 5 texture dependencies confirmed; normal preview 275 has none.",flush=True)
if __name__=="__main__":main()
