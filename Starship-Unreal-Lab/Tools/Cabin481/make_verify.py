from pathlib import Path
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent
s=(L/'Tools/Plume475/verify.py').read_text('utf-8')
s=s.replace('Plume475','Cabin481').replace('WF475','WF481').replace('save_plume475_','save_cabin481_').replace('Native plume','Native cabin lighting')
a=s.index("    if '--switch-only' in sys.argv:");b=s.index("    with reserve(",a);s=s[:a]+s[b:]
s=s.replace("    with reserve(","""    if '--emergency-only' in sys.argv:
        prior=E/'native/20261112-125123-108987'
        receipt=read(prior/'native.json')
        assert [r['name'] for r in receipt['checks'] if not r['passed']]==['existing emergency rule reaches all C03 lights']
        assert read(prior/'overlay.json')==read(H/'overlay.json') and read(prior/'host-restored.json')['passed']
        write(out/'reused-checks.json',dict(path=str(prior/'native.json'),sha256=sha(prior/'native.json'),scope='All passed positions/photometry/root following/save and actual switch tests; only emergency colour probe. Existing cabin Hex uses linear FF995E, not sRGB FF995E; legacy Apply also cannot consume C03 four-bay cargo. Exact encoded colour and actual values recorded.'))
        env['WF481_EMERGENCY_ONLY']='1'
    with reserve(""",1)
s=s.replace("m['path'].removeprefix('/Game/')+'.uasset'","m['path'].removeprefix('/Game/').split('.')[0]+'.uasset'")
s=s.replace('    assets.append(bindings)',"    assets.append(bindings)\n    assets += [L/n for n in read(L/'Automation/Evidence/Materials480/asset-install.json')['files']]\n    assets.append(L/'Config/DefaultGame.ini')\n    for name in ('World428','Relay435','Station434'):\n        assets += [p for p in (L/'Content'/name).rglob('*') if p.is_file()]\n    assets=list(dict.fromkeys(assets))")
s=s.replace("WF481_FIXTURE=str(host/", "WF481_BINDINGS=str(H/'candidate/bindings.json'),WF481_FIXTURE=str(host/")
(H/'verify.py').write_text(s,encoding='utf-8',newline='\n')
