"""Generate the fixed GP008 isolated preview driver from the reviewed P2 guard."""
from pathlib import Path
L=Path(__file__).resolve().parents[1]
s=(L/'Tools/Verify-InterceptorP2-GPU.py').read_text('utf-8')
s=s.replace('MAIN223-P2','MAIN224-GP008').replace('InterceptorP2-20261029','CombatFeedback224-20261029').replace('gpu-run223','gpu-run224').replace('interceptor223-marker','combat224-marker').replace('WayfarerInterceptor223','WayfarerCombat224').replace('interceptor223-','combat224-')
s=s.replace("shutil.copytree(source/'Content/InterceptorP2',host/'Content/InterceptorP2');shutil.copytree(source/'Input',host/'Input');shutil.copy2(source/'p2-marker.json',host/'p2-marker.json')", """shutil.copytree(source/'Content/CombatFeedback224',host/'Content/CombatFeedback224')
        p2=read(LAB/'Automation/Evidence/InterceptorP2-20261029/gpu-run223.json');p2host=Path(p2['host'])
        assert read(LAB/'Automation/Evidence/InterceptorP2-20261029/review.json')['prototypeAccepted']
        shutil.copytree(p2host/'Content/InterceptorP2',host/'Content/InterceptorP2')""")
s=s.replace('Tools/InterceptorP2-preview-body.inc','Tools/CombatFeedback224-preview-body.inc')
s=s.replace('Components/RectLightComponent.h\\"', 'Components/RectLightComponent.h\\"')
s=s.replace('#include "Components/RectLightComponent.h"', '#include "Components/RectLightComponent.h"\\n#include "ProceduralMeshComponent.h"\\n#include "Materials/MaterialInstanceDynamic.h"')
s=s.replace("shutil.copy2(LAB/'Tools/InterceptorP2-fixture.py',host/'interceptor_fixture.py')", """# Assembly has already passed P2 native/GPU review. Only add the isolated procedural quad dependency.
        build=plugin/'Source/WayfarerRuntime/WayfarerRuntime.Build.cs'
        code=build.read_text('utf-8');code=code.replace('PCHUsage =', 'PrivateDependencyModuleNames.Add("ProceduralMeshComponent"); PCHUsage =');build.write_text(code,'utf-8')
        project=read(host/'WayfarerStartupQA.uproject');project['Plugins'].append(dict(Name='ProceduralMeshComponent',Enabled=True));write(host/'WayfarerStartupQA.uproject',project)""")
s=s.replace("('WayfarerRuntime','PythonScriptPlugin','EditorScriptingUtilities')", "('WayfarerRuntime','PythonScriptPlugin','EditorScriptingUtilities')")
s=s.replace("assert status.get('assemblePassed');gpu=True", "assert status.get('buildPassed');gpu=True")
s=s.replace('Read-InterceptorPreviewSecurity.ps1','Read-CombatPreviewSecurity.ps1')
s=s.replace("len(report['images'])==20", "len(report['images'])==20")
s=s.replace("assert action in (['prepare'],['build'],['assemble'],['render'])", "assert action in (['prepare'],['build'],['render'])")
(L/'Tools/Verify-CombatFeedback224-GPU.py').write_text(s,'utf-8')
s=(L/'Tools/Read-InterceptorPreviewSecurity.ps1').read_text('utf-8').replace('MAIN223-P2','MAIN224-GP008').replace('InterceptorP2-20261029','CombatFeedback224-20261029')
(L/'Tools/Read-CombatPreviewSecurity.ps1').write_text(s,'utf-8')
body=(L/'Tools/InterceptorP2-preview-body.inc').read_text('utf-8')
prefix=body.split('    FAssetCompilingManager::Get()')[0]
capture=body[body.index('    FAssetCompilingManager::Get()'):body.index('    auto SetLOD=')]
capture=capture.replace('if(Isolated)for(auto C:Parts)Capture->ShowOnlyComponent(C);','if(Isolated){if(!Board)for(auto C:Parts)Capture->ShowOnlyComponent(C);for(auto C:Effects)Capture->ShowOnlyComponent(C);if(Occluder)Capture->ShowOnlyComponent(Occluder);}')
capture=capture.replace('INTERCEPTOR223','COMBAT224')
capture=capture.replace('{"forcedLodModel",Parts[0]->ForcedLodModel}', '{"frame",CurrentFrame},{"board",Board},{"tier",Tier},{"effectsEnabled",EffectsEnabled},{"coneEnabled",ConeEnabled}')
setup=(L/'Tools/CombatFeedback224-preview-effects.inc').read_text('utf-8')
shots=(L/'Tools/CombatFeedback224-preview-shots.inc').read_text('utf-8')
(L/'Tools/CombatFeedback224-preview-body.inc').write_text(prefix+setup+capture+shots,'utf-8')
