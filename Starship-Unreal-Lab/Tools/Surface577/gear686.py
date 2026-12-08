"""Isolated finish control for K01 landing supports at the Haven boarding camera."""
import sys
from yard643 import L, Path, read, ref, write, flight_audit, probe

out = L/'Automation/Evidence/Gear686'
normal = out.parent/'Foreground665/normal/static.json'
seed = out.parent/'Crew368/shipping/720/crew368-state-107.json'
observer = Path(__file__).with_suffix('.inl')


def identity():
    return {k: ref(v) for k, v in dict(client=normal, seed=seed, observer=observer, driver=Path(__file__)).items()}


def validate(result):
    assert result['passed'] and not any(result[k] for k in ('osInput','personalSaveAccessed','nativeWindow'))
    stock, coat, restored = result['presentationMetrics']['samples']
    for key in ('eye','rot','fov','exposure'):
        assert stock[key] == coat[key] == restored[key]
    assert stock['bindings'] == restored['bindings'] and len(stock['bindings']) == 8
    for a,b in zip(stock['bindings'], coat['bindings']):
        assert a['mesh'] == b['mesh'] and a['centre'] == b['centre']
        assert a['material'] == a['original'] != b['material'] == 'MI_mat_0015'


if __name__ == '__main__':
    if sys.argv[1] == 'build':
        out.mkdir(exist_ok=True)
        write(out/'inputs.json',identity())
        flight_audit.OUT = out/'build'
        flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity, audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerConsole603Audit.inl'}, edit_source=lambda name, raw: observer.read_bytes(),
            marker='Haven gear686 finish')
    elif sys.argv[1] in ('720','1080'):
        probe.capture(out,normal,identity,validate,'MAIN686 gear finish',seed=seed,height=int(sys.argv[1]))
