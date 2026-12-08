"""Reuse the existing import/hidden-native guards, with new scoped inputs."""
from pathlib import Path
H=Path(__file__).parent;L=H.parents[1]
for src,dst in [('carriage_import_assets.py','import_assets.py'),('carriage_native_assets.py','native_assets.py'),('carriage_check_import.py','check_import.py')]:
    s=(L/'Tools/Vessel457'/src).read_text('utf-8-sig')
    s=s.replace('Vessel457/carriage-native','Vessel460/cockpit-native').replace('Inspection457/C03Carriage','Inspection460/C03Cockpit')
    s=s.replace('candidate-p2-lift-support-r1','candidate-p3-cockpit-r1').replace('WF457C_','WF460_').replace('carriage_native_assets.py','native_assets.py')
    s=s.replace("assert read(OUT.parent/'carriage-cpu.json')['identityVerified']", "prior=read(LAB/'Automation/Evidence/Vessel459/cockpit-registration.json')\nassert prior['hashesPassed'] and sha(P/'SHA256SUMS.txt')==prior['sha256']\nfor item in read(P/'manifest.json')['fbx'].values():assert sha(P/item['fbx'])==item['sha256']")
    (H/dst).write_bytes(s.encode())
s=(L/'Tools/Vessel458/verify.py').read_text('utf8').replace('Vessel458','Vessel460').replace('MAIN458','MAIN460')
s=s.replace("    rover=False","    from prepare import build\n    build()")
s=s.replace("assets=read(LAB/'Automation/Evidence/Vessel452/native/assets.json')['meshes'] | read(LAB/'Automation/Evidence/Vessel454/native/assets.json')['meshes'] | read(LAB/'Automation/Evidence/Vessel455/repair-native/assets.json')['meshes']", "assets={}\n    for path in ('Vessel452/native','Vessel454/native','Vessel455/repair-native','Vessel456/support-native','Vessel457/carriage-native','Vessel460/cockpit-native'):\n        assets.update(read(LAB/('Automation/Evidence/'+path+'/assets.json'))['meshes'])")
start=s.index('    for p in (LAB/\'Tools/Vessel456/candidate\').rglob')
end=s.index('    for p in (HERE/',start);s=s[:start]+s[end:]
s=s.replace("'-MaxParallelActions=3'","'-ForceHeaderGeneration','-MaxParallelActions=3'")
s=s.replace('WF458_','WF460_')
s=s.replace("WF460_SCENE=str(LAB/'Automation/Evidence/Vessel455/repair-scene.json'),WF460_ORACLES=str(LAB/'Automation/Evidence/Vessel455/repair-oracles.json')", "WF460_SCENE=str(E/'scene.json'),WF460_SEED=str(Path(read(LAB/'Automation/Evidence/Vessel459/native-current.json')['folder'])/'snowowl.json')")
s=s.replace("    env['WF460_SITES']=str(E/'sites.json')", "    env['WF460_MOUNTS']=str(E/'bindings.json')")
s=s.replace("    env['WF460_ROUTES']=str(E/'routes.json')", "    env['WF460_ROUTES']=str(LAB/'Automation/Evidence/Vessel455/routes.json')")
s=s.replace("sites=sha(E/'sites.json'),reusedCandidate={str(p):sha(p) for p in (LAB/'Tools/Vessel456/candidate').rglob('*') if p.is_file()},scene=sha(LAB/'Automation/Evidence/Vessel455/repair-scene.json'),oracles=sha(LAB/'Automation/Evidence/Vessel455/repair-oracles.json')", "mounts=sha(E/'bindings.json'),scene=sha(E/'scene.json')")
s=s.replace('C03 two cooling service contact poses, interrupted/released work and return. Reuse prior navigation/geometry; no gameplay repair progress, saves or GPU.', 'C03 cockpit import, three instrument mount transforms and actual four-bay projection; no gameplay changes, save writes or GPU. Reuse previous mechanisms, routes, fleet transaction, robot and port results.')
s=s.replace("                if p in times:os.utime(p,ns=times[p])", "                # First composed candidate: fresh times avoid old overlay .obj reuse.\n                if False:os.utime(p,ns=times[p])")
s=s.replace("'robot',out", "'instruments',out")
(H/'verify.py').write_bytes(s.encode())
print('Scoped tools prepared')
