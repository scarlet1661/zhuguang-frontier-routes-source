"""Adapt the accepted isolated native runner for this specific overlay."""
from pathlib import Path
P=Path(__file__).parent
s=(P.parent/'Cold466/verify.py').read_text('utf8')
s=s.replace('Equal-exposure native cold-role experiment','Isolated C03 standby-cooling experiment').replace('Cold466','Cold467').replace('cold466','cold467').replace('MAIN466','MAIN467').replace('WF466','WF467').replace('thermal.inl','standby.inl')
s=s.replace("['Tools/Cold467/verify.py','Tools/Cold467/standby.inl']", "['Tools/Cold467/verify.py','Tools/Cold467/standby.inl',*[str((HERE/'candidate'/x['path']).relative_to(L)) for x in read(HERE/'overlay.json')['files']]]")
s=s.replace('One native equal-exposure comparison of current C03, original K01 and paid max-cold K01. No gameplay edits. Current faulty-release fixes are not retested, no GPU, routes, collision, release or personal-save access.',
            'Isolated C03 automatic standby, truthful fault projection and existing owned-pump repair/save regression. One unchanged K01 control reuses MAIN466. No speed/price, schema, route/collision, GPU, production source or release changes.')
s=s.replace("#include \"WayfarerFleet.h\"')", "#include \"WayfarerFleet.h\"\\n#include \"WayfarerInterface225.h\"\\n#include \"WayfarerPumpStock.h\"')")
s=s.replace("old=read(L/'Automation/Evidence/Specialization437/native-current.json');cold=Path(old['journeyFolder'])/'cold-ready.json'", "old=read(L/'Automation/Evidence/Cold466/native-current.json');cold=Path(old['folder'])/'specialist-configured.json'\n    baseline=Path(old['folder'])/'comparison.json'")
s=s.replace('for p in (seed,cold)', 'for p in (seed,cold,baseline)')
s=s.replace('WF467_COLD=str(cold),', 'WF467_COLD=str(cold),WF467_BASELINE=str(baseline),')
s=s.replace("(HERE/'standby.inl').read_text('utf8')", "(HERE/('hot.inl' if '--hot-only' in sys.argv else 'standby.inl')).read_text('utf8')")
s=s.replace("WF467_OUT=str(out),", "WF467_OUT=str(out),WF467_HOT=str(E/'native/20261111-201155-876100/standby-unrepaired.json'),")
s=s.replace("write(E/'native-current.json',", "write(E/('hot-current.json' if '--hot-only' in sys.argv else 'native-current.json'),")
s=s.replace('        changes[harness]=code', '''        for row in read(HERE/'overlay.json')['files']:
            assert sha(L/src/row['path'])==row['productionSHA256'],'Production changed: reread candidate diff'
            p=HERE/'candidate'/row['path'];assert sha(p)==row['candidateSHA256']
            q=host/src/row['path'];changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
        write(out/'overlay.json',read(HERE/'overlay.json'))
        changes[harness]=code''')
s=s.replace('Native cold-role comparison complete','Native standby candidate verified')
(P/'verify.py').write_bytes(s.encode('utf8'))
print('Prepared MAIN467 native runner from accepted MAIN466 safety harness.')
