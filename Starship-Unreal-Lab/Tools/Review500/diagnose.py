"""Reproduce the actual C03 scene load, with original light data and no GPU."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Review496 import verify as runner
source=(L/'Tools/Review496/probes.cpp').read_text('utf8')
prefix=source[:source.index('    const FString Proof=')]
prefix=prefix.replace('#include "WayfarerWorld.h"','#include "WayfarerWorld.h"\n#include "WayfarerVesselInterior.h"\n#include "Components/PointLightComponent.h"')
world=source[source.index('    TGuardValue<bool> Client'):source.index('    Ship->SetDocked')]
body=r'''
    const auto Binding=Parse(Read(FPaths::ProjectContentDir()/TEXT("Vessels/C03/bindings.json")));
    const auto Scene=M(Binding,"scene");List Values;TSet<FString> Ids;
    for(auto V0:A(Scene,"lights")){
        auto Row=V0->AsObject();auto D=A(Row,"direction");FVector Direction(D[0]->AsNumber(),D[1]->AsNumber(),D[2]->AsNumber());
        Values.Add(V(Make({{"id",S(Row,"id")},{"duplicate",Ids.Contains(S(Row,"id"))},{"type",S(Row,"type")},
            {"direction",Direction.ToString()},{"norm2",Direction.SizeSquared()},{"unit",FMath::IsNearlyEqual(Direction.SizeSquared(),1.,.001)},
            {"intensity",N(Row,"sourceIntensity")},{"range",N(Row,"rangeCm")},{"cone",N(Row,"coneDegrees")}})).Data);
        Ids.Add(S(Row,"id"));
    }
    Save(TEXT("light-values.json"),Make({{"lights",Values}}));
    WFVesselInterior::FScene Actual;const bool Loaded=Actual.Build(*W,Scene,Error);
    Save(TEXT("scene-load.json"),Make({{"loaded",Loaded},{"error",Error}}));
    Check(TEXT("actual C03 scene load with authored loading lights"),Loaded);
    return Finish();
}
'''
(T/'probes.cpp').write_bytes((prefix+world+body).encode('utf8'))
write(T/'baseline.json',{})
t=(L/'Tools/Review496/verify.py').read_text('utf8').replace("E = L/'Automation/Evidence/Review496'","E = L/'Automation/Evidence/Review500/diagnostic'").replace('save_industrial497_','save_light500_')
needle="    write(out/'asset-inputs.json',asset_inputs)"
t=t.replace(needle,"""    manifest=read(L/'Automation/Evidence/Interstellar494/ordinary-assets.json')
    extra={r['target']:r['sha256'] for r in [*manifest['meshes'],manifest['bindings']]}
    extra.update(manifest['dependencies'])
    for name,digest in extra.items():
        p=L/name;q=host/name;assert sha(p)==digest;asset_inputs[name]=digest
        if not q.exists() or sha(q)!=digest:changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
"""+needle)
t=t.replace("HERE/'verify.py'","HERE/'diagnose.py'")
exec(compile(t,str(L/'Tools/Review496/verify.py'),'exec'),runner.__dict__)
runner.HERE=T
runner.main()
