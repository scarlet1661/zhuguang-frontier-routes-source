"""Capture the actual return chooser using an isolated synthetic campaign and the released cook."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "Patrol334"))
import flight_audit as audit

out = audit.LAB / "Automation/Evidence/Emergency339/shipping"
audit.OUT = out


def supply_seed(filename, raw):
    text = raw.decode("utf-8-sig")
    if filename == "WayfarerSmoothFlight.cpp":
        check = "if(!Equal(V(WFSmoothFlight::Record(CP,CS)).Data,V(D).Data))return false;"
        text = audit.once(text, check, '''if(!Equal(V(WFSmoothFlight::Record(CP,CS)).Data,V(D).Data)){
            const auto Canon=WFSmoothFlight::Record(CP,CS);auto Delta=Make();
            for(const auto& Pair:Canon->Values){
                const auto Other=D->Values.Find(Pair.Key);
                if(Other&&!Equal(Pair.Value,*Other)){
                    auto Row=Make();Row->SetField(TEXT("computed"),Pair.Value);Row->SetField(TEXT("saved"),*Other);
                    Delta->SetObjectField(Pair.Key,Row);
                }
            }
            ::ReturnAuditProjection=Json(Delta);return false;
        }''')
        return ('#include "CoreMinimal.h"\nFString ReturnAuditProjection;\n'+text).encode('utf8')
    text = '#include "CoreMinimal.h"\nextern FString ReturnAuditProjection;\n' + text
    text = '#include "WayfarerDriveDamage.h"\n#include "WayfarerFlightPath.h"\n#include "WayfarerCatalog.h"\n' + text
    before = '        if(!FWayfarerSession::Valid(Initial))'
    return audit.once(text, before, '''        if(Phase==80){
            FString Raw;
            if(FFileHelper::LoadFileToString(Raw,*(Directory/TEXT("audit-seed.json"))))Initial=Parse(Raw);
            else {''' + (here/"ShippingSeed.inl").read_text("utf8") + '''}
            if(!FWayfarerSession::Valid(Initial)){
                const auto D=M(M(Initial,"flight"),"stellar_transfer"), Path=M(D,"path"), Src=M(Path,"source");
                WFTransit::FPlan P;WFTransit::FState S0;WFFlightPath::FPath Curve;
                const auto Entry=A(Src,"entry");
                const bool SourceOk=WFTransit::Restore(Src,P,S0), CurveOk=WFFlightPath::Restore(Path,Curve);
                const auto SourcePlan=WFTransit::Plan(S(Src,"origin"),S(Src,"destination"),
                    FVector3d(Entry[0]->AsNumber(),Entry[1]->AsNumber(),Entry[2]->AsNumber()),B(Src,"manualEntry"),I(Src,"rules")==4);
                const auto Can=SourcePlan.Valid?WFFlightPath::Build(SourcePlan,N(Path,"radius")):WFFlightPath::FPath{};
                const auto Info=Make({{"terms",WFCatalog::ValidStateTerms(Initial)},{"stellar",FWayfarerSession::ValidStellar(Initial)},
                    {"hull",WFDriveDamage::ValidHull(Initial)},{"encounter",WFSecurity::ValidVoyage(Initial)},{"economy",WFEconomy::Valid(Initial)},
                    {"source",SourceOk},{"curve",CurveOk},{"flight",WFTransit::Restore(D,P,S0)},
                    {"sourceExpected",S(Src,"signature")},{"sourceActual",SourcePlan.Valid?S(WFTransit::Record(SourcePlan,{0,true}),"signature"):FString()},
                    {"curveExpected",S(Path,"geometryHash")},{"curveActual",Can.Valid?S(WFFlightPath::Record(Can),"geometryHash"):FString()}});
                Set(Info,"projectionMismatch",::ReturnAuditProjection);Error=Json(Info);return false;
            }
        }
''' + before).encode("utf8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["build", "720", "1080", "cross-config", "pin-journey"])
    p.add_argument("--stopover", action="store_true", help="Use the separate MAIN340 candidate and its stopover capture.")
    p.add_argument("--yard", action="store_true", help="Exercise inspection and both read-only quote sources at the stopover.")
    p.add_argument("--journey", type=Path)
    args = p.parse_args()
    if args.stopover or args.action=="cross-config":
        out=audit.LAB/"Automation/Evidence/Return340/shipping"
        audit.OUT=out
    if args.yard:
        args.stopover=True
        out=audit.LAB/"Automation/Evidence/Yard341/shipping"
        audit.OUT=out
    if args.action == "build":
        audit.build(prepare=lambda: out.mkdir(exist_ok=True, parents=True),
                    audit=here/"ReturnShipping.inl", marker="confirm actual return choice",
                    edit_names={"WayfarerPackageAudit.cpp","WayfarerSmoothFlight.cpp"}, edit_source=supply_seed)
    else:
        if args.action in ("cross-config","pin-journey") and not args.journey:
            p.error("Supply the verified Development journey")
        if not args.journey:
            if args.stopover:p.error("stopover requires the Development journey")
            audit.render(int(args.action), expected_samples=3)
            sys.exit(0)
        journey = audit.read(args.journey)
        assert journey["task"]=="MAIN339" and journey["passed"] and not journey["personalSaveAccessed"]
        seed = journey["metrics"]["returnChoiceSeed"]
        assert seed["voyage"]["interception"]["phase"]=="await" and seed["ship_drive"]["starboard_drive"]["breached"]
        # Keep the actual engine float spelling, including signed zero in saved transforms.
        raw = args.journey.read_text("utf-8-sig").split('"returnChoiceSeed":', 1)[1].lstrip()
        value, end = json.JSONDecoder().raw_decode(raw)
        assert value == seed
        encoded=raw[:end].encode("utf-8-sig")
        if args.action=="pin-journey":
            path=args.journey.resolve()
            assert path.is_relative_to((audit.LAB/"Automation/Evidence/Emergency339").resolve())
            assert seed["flight"]["stellar_transfer"]["path"]["rules"]==2
            reopened=audit.read(path.with_name("reopen.json"))
            assert reopened["passed"] and not reopened["personalSaveAccessed"] and reopened["finalState"]==journey["finalState"]
            audit.write(audit.LAB/"Automation/Evidence/Return340/development.json",
                        dict(journey=path.relative_to(audit.LAB).as_posix(),sha256=audit.sha(path),
                             seedSha256=hashlib.sha256(encoded).hexdigest(),reopenSha256=audit.sha(path.with_name("reopen.json"))))
            sys.exit(0)
        cpu=args.action=="cross-config"
        audit.render(720 if cpu else int(args.action), seed=encoded,
                     expected_samples=0 if cpu else 7 if args.yard else 4 if args.stopover else 3,
                     logic_only=cpu, stopover=args.stopover, yard=args.yard)
