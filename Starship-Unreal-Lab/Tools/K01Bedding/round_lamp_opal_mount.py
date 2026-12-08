"""Mount exactly one cooked version of the opal instance for this private review."""
from service_wall_client import LAB,game,exterior
from service_wall_b3_client import packet


def mount(reference,base,wall):
    original=reference/"bundle"
    out=reference/"opal-calibrated"
    target=out/"mesh-bundle-without-opal"
    target.mkdir(exist_ok=True)
    if not (target/"files.json").exists():
        name="z"*36+"K01LampReferenceWithoutOpal_798_P"
        for response in ("pak.txt","io.txt"):
            old=(original/response).read_text("utf-8").splitlines()
            keep=[line for line in old if "/MI_K01_Lamp_Opal." not in line]
            assert len(old)-len(keep)==2 and len(keep)==15,(response,len(old),len(keep))
            (target/response).write_text("\n".join(keep)+"\n",encoding="utf-8")
        commands=target/"commands.txt"
        commands.write_text(f'-Output="{target/(name+".utoc")}" -ContainerName={name} -ResponseFile="{target/"io.txt"}"\n',encoding="utf-8")
        cooked=LAB/"Automation/Work/K01LampRefCook/Windows"
        meta=cooked/"HostProject/Metadata"
        opts=["-unattended","-NoCrashDialog","-notraceserver","-notracethreading","-traceautostart=0"]
        tool=str(game.engine/"UnrealPak.exe")
        with exterior.reserve("cook"):
            game.run_tool([tool,game.project,"-CreateGlobalContainer="+str(target/"global.utoc"),"-CookedDirectory="+str(cooked),
              "-Commands="+str(commands),"-ScriptObjects="+str(meta/"scriptobjects.bin"),"-PackageStoreManifest="+str(meta/"packagestore.manifest"),
              *opts],game.host,"iostore",target)
            game.run_tool([tool,str(target/(name+".pak")),"-Create="+str(target/"pak.txt"),*opts],game.host,"pak",target)
        game.write(target/"files.json",{name+ext:game.digest(target/(name+ext)) for ext in (".pak",".utoc",".ucas")})
    geom=packet(base,target,out/"unique-meshes")
    geom=packet(geom,wall,out/"unique-meshes-with-wall")
    lit=packet(geom,reference/"light/bundle",out/"unique-meshes-lit")
    return packet(lit,out/"bundle",out/"unique-mounted")
