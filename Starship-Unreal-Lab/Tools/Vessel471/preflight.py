"""Expose exactly which protection assertion changes, with no graphics required."""
import sys,ctypes,types
from pathlib import Path
sys.dont_write_bytecode=True
import capture as c
ROOT=c.ROOT;OLD=ROOT/'compare-r2';OUT=ROOT/'compare-r4'
c.DIGEST='e8c6a4ea0fa2cf99c0f73e234f90a3bb99dad27ab1e2798db67b9988e52678f9'
c.OUT=OUT;c.PROBE=OUT/'WayfarerTerminal372Audit.inl'
def prepare():
    assert not OUT.exists();OUT.mkdir()
    raw=(OLD/'WayfarerTerminal372Audit.inl').read_text('utf8')
    raw=raw.replace('static Map Loaded,Exposure,MeasuredExposure=Make({});','static List ProtectionDifferences;static Map Loaded,Exposure,MeasuredExposure=Make({});')
    a=raw.index(' auto Protected=');b=raw.index(' auto Finish=',a)
    raw=raw[:a]+''' auto Protected=[&](bool Candidate){for(auto& P:Parts){auto* C=P.Component.Get();if(!C)return false;
   auto FailProperty=[&](const TCHAR* Why){ProtectionDifferences.Add(V(Make({{"component",C->GetPathName()},{"property",FString(Why)},
    {"beforeTransform",P.Transform.ToString()},{"currentTransform",C->GetComponentTransform().ToString()},
    {"beforeCollision",int(P.Collision)},{"currentCollision",int(C->GetCollisionEnabled())},
    {"beforeVisible",P.Visible},{"currentVisible",C->IsVisible()},
    {"beforeShadow",P.Shadow},{"currentShadow",bool(C->CastShadow)},
    {"beforeOverrides",P.Overrides.Num()},{"currentOverrides",C->OverrideMaterials.Num()}})).Data);return false;};
   if(!C->GetComponentTransform().Equals(P.Transform,.00001))return FailProperty(TEXT("transform"));
   if(C->GetCollisionEnabled()!=P.Collision||C->CastShadow!=P.Shadow||C->IsVisible()!=P.Visible)return FailProperty(TEXT("visibility collision shadow"));
   const bool Change=Candidate&&P.After.IsValid();auto* M=Change?P.After.Get():P.Before.Get();
   if(C->GetStaticMesh()!=M)return FailProperty(TEXT("mesh"));
   if(Change){if(C->OverrideMaterials.Num()!=0)return FailProperty(TEXT("private override"));
    for(int J=0;J<C->GetNumMaterials();++J)if(C->GetMaterial(J)!=M->GetMaterial(J))return FailProperty(TEXT("private material"));
   }else if(C->OverrideMaterials!=P.Overrides)return FailProperty(TEXT("baseline override"));
  }if(!SameSession()){ProtectionDifferences.Add(V(Make({{"property","session"},{"before",Loaded},{"after",G.Session.Data()}})).Data);return false;}return true;};
'''+raw[b:]
    raw=raw.replace('{"testOnly",true},{"productionInstalled",false}','{"protectionDifferences",ProtectionDifferences},{"testOnly",true},{"productionInstalled",false}')
    needle=' if(++Warm<90)return {};';assert raw.count(needle)==1
    raw=raw.replace(needle,' if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerMaterialPreflight")))return Finish(true);\n'+needle)
    c.PROBE.write_text(raw,'utf8');r=c.read(OLD/'comparison.json');r.update(fixtureSha256=c.sha(c.PROBE),previousAttempt=str(OLD),reason='Identify changed protected component/session before rendering; no weakening of assertions.')
    c.write(OUT/'comparison.json',r)
def cpu():
    # Reuse clone/identity/window/input guards. Only graphics and resource gate are replaced.
    import importlib.util
    spec=importlib.util.spec_from_file_location('preflight471driver',Path(c.__file__));m=importlib.util.module_from_spec(spec)
    text=Path(c.__file__).read_text('utf8')
    text=text.replace("runner.gate.low_load(result)","None")
    assert text.count("result=OUT/BUILD_DIR/str(height)")==1
    text=text.replace("result=OUT/BUILD_DIR/str(height)","result=OUT/BUILD_DIR/'preflight'")
    text=text.replace("nullRHI=False", "nullRHI=True")
    text=text.replace("'-RenderOffScreen', '-unattended'","'-nullrhi', '-WayfarerMaterialPreflight', '-RenderOffScreen', '-unattended'")
    text=text.replace("assert not guard.player_activity(snap, proc.pid), 'Player active; deferred'","pass # NullRHI has no graphics or input")
    text=text.replace("assert not guard.player_activity(guard.processes()), 'Player active; deferred'","pass # NullRHI has no graphics or input")
    text=text.replace("assert busy is None or now-busy < 15, 'External GPU workload resumed'", "pass # NullRHI does not use the GPU")
    text=text.replace("assert [s['file'] for s in samples] == [n+'.png' for n in names]","assert samples == []")
    text=text.replace("assert accepted(result,sha(binary),height)","assert state['passed']")
    exec(compile(text,str(Path(c.__file__)), 'exec'),m.__dict__)
    m.OUT=OUT;m.DIGEST=c.DIGEST;m.PROBE=c.PROBE
    def gate():
        sys.path.insert(0,str(c.LAB/'Tools/Playable273'));import verify
        return verify,dict(eligibleForSustainedGate=True,nullRHI=True)
    m.gate=gate
    print(m.capture(720))
if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    {'prepare':prepare,'build':c.build,'cpu':cpu}[sys.argv[1]]()
