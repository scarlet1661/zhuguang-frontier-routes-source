import datetime,sys
from pathlib import Path
sys.dont_write_bytecode=True
from shipping import OUT,E,LAB,paths,read,write,sha

def main():
    _,candidate=paths();p=read(OUT/"plan.json");static=read(OUT/"static.json")
    container=read(OUT/"container-review.json");gate=read(OUT/"gpu-gate.json")
    assert container["verified"] and len(container["archivedAssets"])==6 and container["oldMatches"]==0
    assert static["passed"] and static["testOnly"]
    gfx=[]
    for size in (1080,720):
        if (OUT/f"shipping-{size}.json").exists():
            s=read(OUT/f"shipping-{size}.json")
            gfx.append(dict(size=size,executionPassed=s["passed"],phase=s["phases"],evidence=s["output"],
                frameIndex=(OUT/f"frame-index-{size}.json").is_file()))
    old=read(E/"Flight275-20261031/playable/installed.json")
    cleanup=read(OUT/"cleanup.json") if (OUT/"cleanup.json").exists() else None
    write(OUT/"review.json",dict(task="MAIN278",updated=datetime.datetime.now().astimezone().isoformat(),
        client=str(candidate/"Windows"),testOnly=True,buildAndFinalContainerVerified=True,archivedAssets=list(p["acceptedAssets"]),
        executableSha256=static["hashes"]["WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe"],
        actualPackagedConfig=container["configFromPak"],oldPreviewHadWorldLayer=False,protectedProductionFileCount=len(p["production"]),
        forwardSightlines=read(OUT/"forward-sightlines.json")["results"],graphicsGate=gate,
        shippingGraphicalRuns=gfx,gpuAppearanceAccepted=False,gameplayScreenshotsNew=any(r["frameIndex"] for r in gfx),
        currentPreviewStillAt275=old["installed"],publicPreviewUpdated=False,desktopUpdated=False,installedInEditor=False,
        personalSaveAccessed=False,unityChanged=False,authorRepair=read(OUT/"terrain-e277/review.json"),
        cleanup=cleanup,pending=[
            "Shipping 1080p and 720p: use synthetic flight, seat and chase views, manual braking/resume, reload and dock.",
            "Inspect actual pixels for bright limb/terminator, occlusion by the ship/HUD/glass and background stability. A CPU intersection is not visible pixels.",
            "Examine near references and quantum motion in the empty-forward-frustum intervals. The distant sky cannot alone supply near-field parallax.",
            "Do not replace the playable or desktop with the audit candidate. Build and verify a normal binary only after visual review."]))
if __name__=="__main__":main()
