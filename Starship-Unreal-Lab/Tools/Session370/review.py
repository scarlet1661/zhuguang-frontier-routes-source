"""Read-only acceptance of MAIN368. Outputs stay outside the frozen delivery."""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
sys.path.insert(0, str(LAB/'Tools/Workflow'))
from handoff import verify, record
from builds import write

PKG = ROOT/'Starship-Interior/artifacts/gameplay-art/ART-UI-11-emergency-return-v1/staging-main368'
SHA = '4fd100b67fda69283f1d027ae06296541565539774ff003656e13fb2af599210'
OUT = LAB/'Automation/Evidence/Session370'
read = lambda p: json.loads(p.read_bytes())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    entries = verify(PKG, SHA)
    assert len(entries) == 18
    prior = read(LAB/'Automation/Evidence/Session369/resources.json')
    inputs, refs, data = [read(PKG/n) for n in ('inputs.json','data/r8.json','data/session-states.json')]
    deps = {name: verify(PKG.with_name(name), refs[name]['sha256sums']) for name in prior['dependencies']}
    images = []
    for name, info in refs['images'].items():
        p = (PKG/info['ref']).resolve()
        parent = PKG.with_name(info['package'])
        assert p.is_relative_to(parent) and p.relative_to(parent).as_posix() in deps[info['package']]
        assert sha(p) == info['sha256']
        images.append(dict(name=name,path=str(p),sha256=info['sha256']))
    assert images == prior['images'] and len(images) == 62
    assert sha(LAB/'Docs/文案评审/玩家界面文案必读.md') == inputs['copyRules']
    identities = {}
    for name in ('failureMatrix','reopen'):
        ref = inputs['receipt368'][name]
        assert sha(ROOT/ref['path']) == ref['sha256']
        identities[name] = ref
    assert sha(ROOT/inputs['receipt368']['path']) == inputs['receipt368']['sha256']
    old = PKG.with_name('staging-main367')
    verify(old, inputs['frozenVerified']['staging-main367'])
    assert sha(PKG/'source-main368/rr.template.html') == sha(old/'source-main367/rr.template.html')
    olddata = read(old/'data/session-states.json')
    # The implementation is unchanged; permit only the stated data changes.
    assert set(olddata) == set(data)
    changes = {}
    for k in olddata:
        if k != 'states': assert olddata[k] == data[k], k
    assert set(olddata['states']) == set(data['states'])
    for name, st in data['states'].items():
        before = olddata['states'][name]
        changed = {k for k in set(st)|set(before) if st.get(k) != before.get(k)}
        assert changed <= {'implies','src','note','reopen'}, (name,changed)
        if changed: changes[name] = sorted(changed)
        if 'implies' in changed:
            assert set(before.get('implies',[])) <= set(st['implies'])
            assert set(st['implies'])-set(before.get('implies',[])) <= {'hired','requested'}
        if 'reopen' in changed: assert name == 'c-bypass' and st['reopen'] == name
    matrix = read(ROOT/identities['failureMatrix']['path'])
    mapping = {
        'hire':('t-c-crew','act:hire'), 'dismiss':('t-c-crew-s0','act:dismiss'),
        'assist':('t-c-crew-s0','act:assist'), 'standby':('t-c-crew-a0','act:standby'),
        'parts':('t-c-crew-a0','act:parts'), 'no_parts':('t-c-crew-a1','act:noparts'),
        'drive_send_starboard':('c-equipped','act:dispatch'),
        'drive_cancel':('c-arrived','act:cancel'), 'drive_authorize':('c-arrived','act:authorize')}
    # Inspect the author data format separately from browser behavior.
    message_checks = []
    for row in matrix['failures']:
        command, layer = row['name'].rsplit('-',1)
        assert command in mapping and layer in ('checkpoint','commit')
        assert row['expected'] == (row['message'] or row['flightNotice'])
        start, action = mapping[command]
        failed = data['states'][data['states'][start]['fails'][action][layer]]
        player_text = failed.get('cardLines',[]) + [failed.get('notice','')]
        assert row['expected'] in player_text, (command,layer,player_text)
        if layer == 'checkpoint' and not command.startswith('drive_'):
            assert row['flightNotice'] not in player_text
            assert row['flightNotice'] in failed['note']
        message_checks.append(dict(command=command,layer=layer,expected=row['expected'],passed=True))
    assert len(message_checks)==18
    OUT.mkdir(parents=True,exist_ok=True)
    source = PKG/'source-main368/r8_shots.js'
    js = source.read_text('utf8')
    needle = 'executablePath: EDGE, headless: true'
    assert js.count(needle)==1
    js = js.replace(needle, needle+", args: ['--disable-gpu','--disable-gpu-compositing']")
    needle = "if (st.kind !== 'text') await p.screenshot({ path: path.join(OUT, String(r), id + '.png') });"
    assert js.count(needle)==1
    js = js.replace(needle,'// Reuse immutable pictures; behavioral assertions unchanged.')
    (OUT/'r8_shots_cpu.js').write_text(js,'utf8')
    write(OUT/'resources.json',dict(task='MAIN370',passed=True,package=str(PKG),packageSha256sums=SHA,
        files=19,images=images,dependencies={k:len(v)+1 for k,v in deps.items()},states=len(data['states']),
        delta=changes,templateUnchanged=True,nativeIdentities=identities,messageChecks=message_checks,
        authorBuildChecksNotRerun=[84,260],reason='Frozen writing builders excluded; delta and identity checked independently.',
        historicalPendingIndexChanged=sha(ROOT/inputs['receipt368']['pendingCaptures']['path'])!=inputs['receipt368']['pendingCaptures']['sha256'],
        latestOriginals=str(LAB/'Automation/Evidence/Session369/originals-for-claude.json'),
        browserScript=dict(source=str(source),sha256=sha(source),assertionsUnchanged=True,changes=['disable GPU','skip duplicate pictures'])))
    record(PKG,SHA)
    print(json.dumps(dict(passed=True,files=19,images=62,changedStates=len(changes))))


if __name__ == '__main__': main()
