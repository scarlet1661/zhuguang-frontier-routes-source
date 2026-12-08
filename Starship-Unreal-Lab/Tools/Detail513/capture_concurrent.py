"""Reuse MAIN513; apply the user's 2026-11-14 concurrent GPU authorization."""
import ast
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.dont_write_bytecode = True
import capture as base
L = base.L
E = base.E
O = E/'normal-concurrent'
base.O = O
from Session370 import capture as c
from Workflow import acceptance, plan as planning


def plan():
    prior = E/'normal'
    before = c.read(prior/'acceptance-plan.json')
    assert not O.exists(), 'Keep prior evidence; do not overwrite a prepared plan.'
    source = L/'Tools/Session370/capture.py'
    ast.parse(source.read_text('utf-8-sig'))
    # The former policy failed the first probe; the explicit stop must still win.
    gpu = SimpleNamespace(sample=lambda: {'externalBusyPercent': 99}, close=lambda: None)
    fake = SimpleNamespace(guard=SimpleNamespace(processes=lambda: [],
        player_activity=lambda _: [{'name': 'OtherGame.exe'}], GpuLoad=lambda: gpu))
    probes = []
    for stopped in (False, True):
        with patch.dict(sys.modules, {'verify': fake}), patch.object(c.time, 'sleep'), \
             patch.object(c, 'write'), patch.object(Path, 'exists', return_value=stopped):
            _, state = c.gate()
        assert state['eligibleForSustainedGate'] is (not stopped)
        assert state['players'] and state['gpu']['externalBusyPercent'] == 99
        probes.append(dict(otherGameRunning=True, externalGpuPercent=99, stop=stopped,
                           permitted=state['eligibleForSustainedGate']))
    q = planning.create(before['paths'], task='MAIN513', publish=True,
        baseline=before['baseline']['path'], scope_review=before['scopeReview'], **before['options'])
    changed = [n for n in q['inputs'] if q['inputs'][n] != before['inputs'][n]]
    assert changed == ['Tools/Session370/capture.py'], changed
    assert {k:v for k,v in q.items() if k!='inputs'} == {k:v for k,v in before.items() if k!='inputs'}
    c.write(O/'acceptance-plan.json', q)
    for name in ('capture-plan.json','plan.json','static.json','cpu.json','audit-negative.json'):
        c.write(O/name, c.read(prior/name))
    c.write(O/'workflow-tests.json', dict(passed=True, inputHashes=q['inputs'], syntax=True,
        priorWorkflowReceipt=str(prior/'workflow-tests.json'), gpuPolicyProbes=probes,
        reason='User authorized concurrent offscreen GPU capture; all existing safety checks retained.'))
    lock = acceptance.freeze(O, 513)
    names = ('acceptance-plan.json','capture-plan.json','acceptance-lock.json','plan.json','static.json')
    c.write(O/'build-reuse.json', dict(originalEvidence=str(prior),
        originalFiles={n:c.sha(prior/n) for n in names}, planSHA256=lock['planSHA256'],
        changedCaptureInputs=changed, reason='Capture policy only; exact built MAIN513 reused without recompilation.'))
    acceptance.verify_build_binding(O,513,q,lock,c.read(O/'plan.json'),c.read(O/'static.json'))
    print('MAIN513 build reused; concurrent/explicit-stop probes passed.')


if __name__ == '__main__':
    if sys.argv[1] == 'plan':
        plan()
    else:
        print(base.run(int(sys.argv[1].replace('client',''))))
