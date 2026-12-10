"""Cook a private, self-contained cockpit mesh/material payload; never stages a player game."""
from pathlib import Path
import argparse, hashlib, json, os, re, subprocess, sys, tempfile

tools=Path(__file__).resolve().parent;lab=tools.parents[2]
out=Path(os.environ.get('K01_NATIVE_OUT',lab/'Automation/Evidence/K01HelmIntegration/native')).resolve()
host=out/'host';pkg=out/'cooked_patch';logs=out/'logs'
for d in (host/'Config',host/'Content',pkg,logs):d.mkdir(parents=True,exist_ok=True)
project=host/'K01Native.uproject'
project.write_text(json.dumps({'FileVersion':3,'EngineAssociation':'5.8','Plugins':[{'Name':n,'Enabled':True} for n in ('PythonScriptPlugin','EditorScriptingUtilities')]}),encoding='utf8')
client_ini=(lab/'Config/DefaultEngine.ini').read_text(encoding='utf-8-sig')
target_sections=('/Script/Engine.RendererSettings','/Script/WindowsTargetPlatform.WindowsTargetSettings','SystemSettings')
match_sections=re.findall(r'^\[([^\]\r\n]+)\][^\n]*\n([^\[]*)',client_ini,re.M)
matched={name:body.strip() for name,body in match_sections if name in target_sections}
if len(matched)!=len(target_sections):raise RuntimeError('Missing Shipping renderer settings')
# [Zen] AutoLaunch=False: with the engine default (true) every editor process runs `zen.exe service status` once in
# FZenServiceInstance::Initialize (UE 5.8 ZenServerInterface.cpp), a short-lived child with a TCP connection that the
# round guard rightly stops on. False selects [Zen.ConnectExisting] (localhost:8558, what -NoZenAutoLaunch already asks
# for) and skips that probe; the private host never launches or manages a storage server.
(host/'Config/DefaultEngine.ini').write_text('\n\n'.join(f'[{k}]\n{matched[k]}' for k in target_sections)+'\n\n[Zen]\nAutoLaunch=False\n',encoding='utf8')
(host/'Config/DefaultGame.ini').write_text('[/Script/UnrealEd.ProjectPackagingSettings]\nbUseIoStore=True\nbUseZenStore=False\nbShareMaterialShaderCode=False\nbSharedMaterialNativeLibraries=False\n+DirectoriesToAlwaysCook=(Path="/Game/K01HelmNative")\n',encoding='utf8')
ue=Path('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64')
engine=ue/'UnrealEditor-Cmd.exe';unrealpak=ue/'UnrealPak.exe'
env=dict(os.environ,K01_NATIVE_OUT=str(out),K01_NATIVE_SOURCE=str(lab/'Automation/Evidence/K01HelmClayOptions/k01-line-cockpit'))
flags=['-Unattended','-NoSplash','-NoSound','-NoCrashDialog','-notraceserver','-trace=none','-NOP4','-NullRHI','-NoZenAutoLaunch','-DDC=NoShared']
def run(task,args):
    logfile=logs/(task+'.log')
    print(task,flush=True)
    with (logs/(task+'-console.log')).open('w',encoding='utf8') as f:
        result=subprocess.run([str(x) for x in args]+[f'-AbsLog={logfile}'],env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:raise RuntimeError(f'{task} exited {result.returncode}, see {logfile}')

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    args=argparse.ArgumentParser();args.add_argument('--reuse-import',action='store_true')
    args.add_argument('--update-glare',action='store_true',help='Update one isolated instance on a previously validated native baseline.')
    args.add_argument('--iterate',action='store_true',help='Reuse unchanged cooker assets after an independently validated detail import.')
    args.add_argument('--add-footwell-light',action='store_true',help='Add the receiver-space light function to an existing validated native host.')
    args.add_argument('--from-blend',type=Path,help='Re-export the editable cockpit and rebuild its baked surface maps before import.')
    a=args.parse_args()
    if a.from_blend and a.reuse_import:args.error('--from-blend requires a fresh import')
    sys.path.insert(0,str(lab/'Tools/Workflow'))
    from resource_budget import acceptance_session
    with acceptance_session():
        if a.from_blend:
            source=a.from_blend.resolve(strict=True)
            if (source.parent/'engine/textures/footwell-surfaces.json').is_file():
                env['K01_NATIVE_SOURCE']=str(source.parent)
            blender=Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')
            for script in ('export_cabin.py','bake_coatings.py','seat_fabric.py'):
                subprocess.run([str(blender),'-b',str(source),'--threads','5','--python-exit-code','1','-P',str(tools/script),'--',str(out)],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
            subprocess.run([sys.executable,str(tools/'pack_finishes.py'),str(out)],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
            subprocess.run([sys.executable,str(tools/'seat_fabric.py'),str(out)],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        if a.update_glare:
            run('glare-import',[engine,project,'-run=pythonscript',f'-script={tools/"ue_glare.py"}','-NoShaderCompile',*flags])
            if not (out/'glare-transfer.json').is_file():raise RuntimeError('Cockpit glare transfer was not saved')
        elif not a.reuse_import and not a.add_footwell_light:
            from split_swatches import split
            split(out)
            from gltf_metrics import measure
            measure(out)
            before=(out/'native-import.json').stat().st_mtime_ns if (out/'native-import.json').exists() else 0
            run('import',[engine,project,'-run=pythonscript',f'-script={tools/"ue_import.py"}','-NoShaderCompile',*flags])
            if not (out/'native-import.json').exists() or (out/'native-import.json').stat().st_mtime_ns==before:raise RuntimeError('Import failed to publish validated mesh receipt')
        if a.add_footwell_light or not (a.reuse_import or a.update_glare):
            run('footwell-light',[engine,project,'-run=pythonscript',f'-script={tools/"ue_footwell_light.py"}','-NoShaderCompile',*flags])
            if not (out/'footwell-light.json').is_file():raise RuntimeError('Footwell light function was not saved')
        if not json.loads((out/'native-import.json').read_text(encoding='utf8')).get('passed'):raise RuntimeError('Cooking requires validated native meshes')
        run('cook',[engine,project,'-run=cook','-targetplatform=Windows','-NoZenStore','-unversioned',*(['-iterate'] if a.iterate or a.update_glare or a.add_footwell_light else []),*flags])
    cooked=host/'Saved/Cooked/Windows';meta=cooked/'K01Native/Metadata'
    files=list(sorted((cooked/'K01Native/Content/K01HelmNative').rglob('*')))
    assets=[f for f in files if f.suffix=='.uasset']; edit=list((host/'Content/K01HelmNative').rglob('*.uasset'))
    if len(assets)!=len(edit):raise ValueError(f'Cooked {len(assets)} of {len(edit)} assets')
    # An editor running SM6 can silently cook only SM5 if the isolated project's
    # Windows targets are absent. Inspect each cooked parent, not its editor slot.
    shaders={}
    for parent in (cooked/'K01Native/Content/K01HelmNative/Materials').glob('M_*.uexp'):
        formats=sorted({x.decode('ascii') for x in re.findall(rb'PCD3D_SM[56]',parent.read_bytes())})
        if 'PCD3D_SM6' not in formats:
            raise RuntimeError(f'{parent.stem} has no native SM6 material for the Shipping renderer: {formats}')
        shaders[parent.stem]=formats
    if not shaders:raise RuntimeError('No cooked cockpit shader parents')
    name='K01HelmNative_999_P'
    for useio,listing,virtual in [(True,'io','K01Native'),(False,'pak','WayfarerCandidate')]:
        lines=[f'"{f}" "../../../{virtual}/{f.relative_to(cooked/"K01Native").as_posix()}"' for f in files if f.is_file()]
        (pkg/(listing+'.txt')).write_text('\n'.join(lines)+'\n',encoding='utf8')
    # UnrealPak refuses to create an archive over an existing filename. Publish the
    # verified complete set only after the cooker has finished writing private files.
    with tempfile.TemporaryDirectory(prefix='containers-',dir=pkg) as scratch:
        fresh=Path(scratch)
        commands=pkg/'commands.txt';commands.write_text(f'-Output="{fresh/(name+".utoc")}" -ContainerName={name} -ResponseFile="{pkg/"io.txt"}"\n',encoding='utf8')
        run('iostore',[unrealpak,project,f'-CreateGlobalContainer={fresh/"global.utoc"}',f'-CookedDirectory={cooked}',f'-Commands={commands}',f'-ScriptObjects={meta/"scriptobjects.bin"}',f'-PackageStoreManifest={meta/"packagestore.manifest"}','-unattended','-notraceserver'])
        run('pak',[unrealpak,fresh/(name+'.pak'),f'-Create={pkg/"pak.txt"}','-unattended','-notraceserver'])
        run('pak-list',[unrealpak,fresh/(name+'.pak'),'-List','-unattended','-notraceserver'])
        for ext in ('.utoc','.ucas','.pak'):
            os.replace(fresh/(name+ext),pkg/(name+ext))
    table={p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in (pkg/(name+ext) for ext in ('.pak','.utoc','.ucas'))}
    audit=json.loads((out/'native-import.json').read_text(encoding='utf8'))
    result={'source':json.loads((out/'source-map.json').read_text(encoding='utf8'))['sha256'],'glbSHA256':sha(out/'K01-helm.glb'),
            'modules':len(audit['meshes']),'compiledTriangles':sum(m['triangles'] for m in audit['meshes']),'materials':audit['materials'],'cookedAssets':len(assets),'shaderFormats':shaders,'patch':table}
    (out/'cooked.json').write_text(json.dumps(result,indent=1),encoding='utf8');print(result,flush=True)
if __name__=='__main__':main()
