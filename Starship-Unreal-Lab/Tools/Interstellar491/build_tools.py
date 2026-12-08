from pathlib import Path
import sys
sys.dont_write_bytecode=True
H=Path(__file__).parent;L=H.parents[1]
s=(L/'Tools/Interstellar490/probes.cpp').read_text('utf-8')
s=s[:s.index('    if(Mode==TEXT("core")){')].replace('WF490','WF491').replace('MAIN490','MAIN491').replace('TRADE490','SCENE491')
s=s.replace('Actual trade panel, cargo model, navigation, SaveStore and ledger in a synthetic two-system roundtrip. No world scene or GPU.',
    'Native map world, physical context and read-only sky/quantum snapshot checks. Not GPU or ordinary Shipping acceptance.')
headers=['WayfarerWorld.h','WayfarerWorldReference.h','WayfarerMechanisms.h','Engine/Engine.h','Engine/World.h','Engine/GameInstance.h','EngineUtils.h','Misc/ScopeExit.h','Components/BoxComponent.h']
s=''.join('#include "'+h+'"\n' for h in headers)+s+(H/'scene.inl').read_text('utf-8')
(H/'probes.cpp').write_text(s,encoding='utf-8',newline='\n')
s=(L/'Tools/Interstellar490/verify.py').read_text('utf-8').replace('Interstellar490','Interstellar491').replace('MAIN490','MAIN491').replace('WF490','WF491').replace('save_interstellar490_','save_interstellar491_')
a=s.index('    seed=Path(');b=s.index('    fixture =',a)
s=s[:a]+'''    proof=Path(read(L/'Automation/Evidence/Interstellar490/native-current.json')['folder'])
    seed=proof/'foreign-before-trade.json'
    asset_inputs={}
    for group in ('World428','Relay435'):
        for p in (L/'Content'/group).rglob('*'):
            if not p.is_file():continue
            q=host/p.relative_to(L);asset_inputs[str(p.relative_to(L))]=sha(p)
            if not q.exists() or sha(q)!=sha(p):changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
    for rel in ('Content/Wayfarer/Maps/WayfarerPlay.umap',):
        p=L/rel;q=host/rel;asset_inputs[rel]=sha(p)
        if not q.exists() or sha(q)!=sha(p):changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
    config=host/'Config/DefaultGame.ini'
    changes[config]=config.read_bytes()+b'\\n[WayfarerWorld]\\nOuterRegionArt=True\\n'
    write(out/'asset-inputs.json',asset_inputs)
'''+s[b:]
s=s.replace('baselineCore=dict(path=str(baseline_core),sha256=sha(baseline_core)),','')
s=s.replace('WF491_SEED=str(seed),','WF491_SEED=str(seed), WF491_PROOF=str(proof),')
s=s.replace("for phase in ('native','reopen','core'):","for phase in ('scene',):")
a=s.index('            old, new=');b=s.index('        finally:\n            for p,data in before.items():',a)
s=s[:a]+s[b:]
s=s.replace("impacts=('core','transaction','navigation')","impacts=('navigation',)")
a=s.index('        scope_review=');b=s.index('    proof=Path(',a)
s=s[:a]+'''        scope_review='Industrial world root, reused accepted station meshes, local collision ownership and system-relative sky/quantum rendering. One read-only refit gate. No transaction/schema change; reuse MAIN490 economic/store proof. Real-map NullRHI only; GPU and ordinary client remain pending.'))
'''+s[b:]
s=s.replace('Foreign-market economic roundtrip and storage checks finished;','Native industrial scene and sky checks finished;')
(H/'verify.py').write_text(s,encoding='utf-8',newline='\n');compile(s,str(H/'verify.py'),'exec')
print('MAIN491 fixed native scene tools prepared')
