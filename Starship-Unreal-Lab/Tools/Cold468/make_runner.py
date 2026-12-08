"""Reuse the guarded MAIN467 host and immutable overlay for one real voyage."""
from pathlib import Path
L=Path(__file__).resolve().parents[2]
p=L/'Tools/Cold467/verify.py'
s=p.read_text('utf8')
s=s.replace('Isolated C03 standby-cooling experiment; production/release stay immutable.', 'Full native cold-freight voyage; reuse the MAIN467 isolated overlay.')
s=s.replace('Cold467','Cold468').replace('MAIN467','MAIN468').replace('WF467','WF468').replace('cold467','cold468')
s=s.replace("L=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=L/'Automation/Evidence/Cold468'", "L=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;CAND=L/'Tools/Cold467';E=L/'Automation/Evidence/Cold468'")
s=s.replace("HERE/'candidate'", "CAND/'candidate'").replace("HERE/'overlay.json'", "CAND/'overlay.json'")
s=s.replace("'Tools/Cold468/standby.inl'", "'Tools/Cold468/journey.inl'")
s=s.replace('Isolated C03 automatic standby, truthful fault projection and existing owned-pump repair/save regression. One unchanged K01 control reuses MAIN466. No speed/price, schema, route/collision, GPU, production source or release changes.', 'One full accept/load/navigation/delivery/unload/reopen voyage per ship, same cold contract and pump fault. Reuse accepted repair, geometry and materials. Record actual settlement and existing next-order fault lifecycle. No cost/speed choice, new schema, GPU or publication.')
s=s.replace("(HERE/('hot.inl' if '--hot-only' in sys.argv else 'standby.inl'))", "(HERE/'journey.inl')")
s=s.replace("    baseline=Path(old['folder'])/'comparison.json'", "    baseline=Path(old['folder'])/'comparison.json'\n    bindings=L/'Content/Vessels/C03/bindings.json'")
s=s.replace('(seed,cold,baseline)', "(seed,cold,baseline,bindings,L/'Config/DefaultGame.ini')")
s=s.replace("WF468_HOT=str(E/'native/20261111-201155-876100/standby-unrepaired.json'),", 'WF468_BINDINGS=str(bindings),')
s=s.replace("E/('hot-current.json' if '--hot-only' in sys.argv else 'native-current.json')", "E/'native-current.json'")
s=s.replace('Native standby candidate verified; source and host restored.', 'Native voyage recorded; production source and host restored.')
(Path(__file__).parent/'verify.py').write_text(s,encoding='utf8',newline='\n')
