"""Targeted NullRHI reopen of the two FBXs delivered with 5eb9c18. No artist working files."""
import ctypes, importlib.util, json, os, re, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
from shipping import OUT,E,LAB,HERE,guard,sha,read,write
ART=LAB.parent/"Starship-Interior/artifacts/gameplay-art/ART-WORLD-03-mining-surroundings-v1"
e=OUT/"terrain-e277";input_dir=ART/"trial-p1-terrain/e277-01/fbx"
report=ART/"source-p1terrain-r2/e277-01/e277-01-report.json"
spec=importlib.util.spec_from_file_location("basis277",HERE.parent/"World277/basis_check.py")
basis=importlib.util.module_from_spec(spec);spec.loader.exec_module(basis)
F=basis.F

def basis_array(path,kind,prop):
    objs=F.find(F.parse_fbx(path),"Objects")[0][2]
    geo=F.find(objs,"Geometry")[0]
    return np.array(next(iter(F._layer(geo,"LayerElement"+kind,prop,prop+"Index").values())))

def main():
    assert guard.normal_token(guard.kernel.GetCurrentProcess())
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    prior=read(E/"MiningTrial277-20261031/native-run.json");assert prior["passed"] and prior["pid"] is None
    host=Path(prior["host"])
    assert host.resolve()==Path(os.environ["TEMP"])/"WayfarerRuntimeBuild/20261031-213640-1d70c730"
    cmd=["powershell","-NoProfile","-NonInteractive","-Command","Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('UnrealEditor-Cmd.exe','UnrealEditor.exe','dotnet.exe')} | Select-Object -ExpandProperty CommandLine"]
    q=subprocess.run(cmd,capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    assert str(host).lower() not in q.stdout.decode(errors="replace").lower()
    git=subprocess.run(["git","-C",str(ART),"show","5eb9c18:./source-p1terrain-r2/e277-01/e277-01-report.json"],capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    assert json.loads(git.stdout)==read(report)
    rec=read(report)["sha256"];root=ART/"trial-p1-terrain/run-09/fbx";rows=[]
    repairs={"SM_W03_Near_NE_LOD0.fbx":17059,"SM_W03_Near_NE_LOD1.fbx":13621}
    assert set(rec)=={x.name for x in input_dir.glob("*.fbx")} and len(rec)==24
    for name,v in rec.items():
        src=root/name;new=input_dir/name
        assert sha(src)==v["source"] and sha(new)==v["out"] and (v["source"]!=v["out"])==(name in repairs)
        if name not in repairs:continue
        meshname=name[:-9];a=F.model_mesh(src,meshname);b=F.model_mesh(new,meshname);assert a==b
        t=basis_array(new,"Tangent","Tangents");bt=basis_array(src,"Tangent","Tangents")
        bn=basis_array(new,"Binormal","Binormals");ob=basis_array(src,"Binormal","Binormals")
        idx=repairs[name];n=np.array(next(iter(b["normals"].values())))
        assert np.flatnonzero(np.any(t!=bt,axis=1)).tolist()==[idx] and np.flatnonzero(np.any(bn!=ob,axis=1)).tolist()==[idx]
        assert np.all(np.isfinite(t)) and np.all(np.isfinite(bn)) and np.linalg.norm(bt[idx])==0
        assert np.max(abs(np.linalg.norm(t,axis=1)-1))<1e-4 and np.max(abs((t*n).sum(axis=1)))<1e-4
        assert abs(abs(np.dot(np.cross(n[idx],t[idx]),bn[idx]))-1)<1e-4
        rows.append(dict(name=new.stem,source=str(new),sha256=v["out"],triangles=len(b["polygons"]),fixedCorner=idx))
    assert len(rows)==2
    inp=host/"Input278Fix";buf=host/"Output278Fix";assert not e.exists() and not inp.exists() and not buf.exists()
    e.mkdir();inp.mkdir();buf.mkdir()
    write(e/"plan.json",dict(authorCommit="5eb9c18",files=rows,unchangedFBX=22));write(inp/"plan.json",dict(files=rows))
    template=(HERE.parent/"World277/native.py").read_text("utf-8")
    script=template.replace("MINING277","MINING278FIX").replace("MAIN277","MAIN278Fix").replace("Input277","Input278Fix").replace("Output277","Output278Fix").replace("Mining277","Mining278Fix")
    (inp/"native.py").write_text(script,"utf-8")
    cmd=[str(Path("C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe")),str(host/"HostProject.uproject"),"-run=pythonscript","-script="+str(inp/"native.py"),"-nullrhi","-unattended","-nosplash","-nosound","-NoAudio","-NoLoadingScreen","-NoCrashDialog","-notraceserver","-notracethreading","-traceautostart=0","-DDC=InstalledNoZenLocalFallback","-DDC-ForceMemoryCache","-stdout","-FullStdOutLogOutput","-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities"]
    env=os.environ.copy();env.update(WAYFARER_MINING278FIX_FIXED="MAIN278Fix",PYTHONDONTWRITEBYTECODE="1",WAYFARER_COMMANDLET="1")
    for phase in ("create","reload"):
        env["WAYFARER_MINING278FIX_PHASE"]=phase
        with (e/(phase+".log")).open("wb") as log:
            p=subprocess.Popen(cmd,cwd=host,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            began=time.monotonic();samples=0
            try:
                while p.poll() is None:
                    assert time.monotonic()-began<420 and guard.normal_token(guard.W.HANDLE(int(p._handle)))
                    assert not guard.windows(p.pid) and not guard.endpoints(p.pid)
                    guard.require_no_authorization(guard.processes(),e/"authorization.json",p.pid);samples+=1;time.sleep(.5)
            finally:
                if p.poll() is None:p.kill();p.wait() # exact retained Popen handle only
        assert p.returncode==0 and read(buf/(phase+"-result.json"))["passed"],phase
        write(e/(phase+"-safety.json"),dict(normalToken=True,windows=0,endpoints=0,samples=samples,exitCode=p.returncode))
    shutil.copytree(buf,e/"buffers")
    meshes=[basis.one(row,e) for row in rows]
    warning=re.compile(r"nearly.zero (?:bi.?normals?|tangents?)|degenerate tangent bases",re.I)
    warnings=[s.strip() for phase in ("create","reload") for s in (e/(phase+".log")).read_text("utf8",errors="replace").splitlines() if warning.search(s)]
    ok=all(v["passed"] and v["zeroTangentVertices"]==0 for v in meshes) and not warnings
    write(e/"review.json",dict(task="MAIN278",repair="E277-01",closed=ok,native=meshes,basisWarnings=warnings,
        rawChecks="24 SHA pinned, other 22 byte-identical; exactly one tangent and bitangent corner per target changed",
        authorInputsUnchanged=all(sha(input_dir/n)==v["out"] for n,v in rec.items()),productionTerrainInstalled=False,gpuVerified=False))
    assert ok,meshes
    print("E277-01 closed on native import and independent reopen",flush=True)
if __name__=="__main__":main()
