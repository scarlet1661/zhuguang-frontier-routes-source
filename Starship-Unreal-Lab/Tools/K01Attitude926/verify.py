"""Observe the ship's pose, path and active exhaust pairs in the actual client."""
import math

def validate(report,files,height=720):
    assert report['passed'] and report['normalEntry'] and report['normalSessionUnchanged']
    samples=report['samples']
    assert [s['file'] for s in samples]==files
    for kind in dict.fromkeys(f.rsplit('-',1)[0] for f in files):
        rows=[s for s in samples if s['file'].startswith(kind+'-')]
        assert rows and all(s['height']==height and s['camera']==rows[0]['camera'] for s in rows)
        port=lambda end,side,face:f'{end}-{side}-{face}'
        pitch=lambda positive:{port(end,side,'lower' if ((end=='fore')==positive) else 'upper') for end in ('fore','aft') for side in ('port','starboard')}
        bank=lambda positive:{port(end,side,'upper' if ((side=='starboard')==positive) else 'lower') for end in ('fore','aft') for side in ('port','starboard')}
        assert not rows[0]['active'] and not rows[-1]['active'],kind
        shifts=[r['shift'] for r in rows]
        for s in rows:assert len(set(s['active']))==len(s['active'])
        if kind.startswith('pitch'):
            up=kind.endswith('up')
            assert any(set(r['active'])==pitch(up) and abs(r['momentPitch'])>.5 for r in rows),kind
            assert any(set(r['active'])==pitch(not up) and abs(r['momentPitch'])>.5 for r in rows),kind
            assert .28<rows[-1]['pitch']*(1 if up else -1)<.4 and max(abs(r['roll']) for r in rows)<.002,kind
        else:
            right=kind.endswith('right')
            spin=sum(math.remainder(b['roll']-a['roll'],math.tau) for a,b in zip(rows,rows[1:]))
            assert abs(spin-(math.tau if right else -math.tau))<.015,(kind,spin)
            if kind.startswith('roll'):
                assert any(set(r['active'])==bank(right) and abs(r['momentRoll'])>.4 for r in rows),kind
                assert any(set(r['active'])==bank(not right) and abs(r['momentRoll'])>.4 for r in rows),kind
            else:
                side=1 if right else -1
                depth=[p[0] for p in shifts]
                assert all(b>=a-.02 for a,b in zip(depth,depth[1:])) and depth[-1]>1200,(kind,depth[-1])
                assert 1180<max(p[1]*side for p in shifts)<1220 and min(p[1]*side for p in shifts)>-2,kind
                assert min(p[2] for p in shifts)<-590 and max(p[2] for p in shifts)>590,kind
                assert math.hypot(shifts[-1][1],shifts[-1][2])<3,(kind,shifts[-1])
                sideports={'side-port','aft-side-port'} if right else {'side-starboard','aft-side-starboard'}
                assert any(sideports<=set(r['active']) and abs(r['side'])>.9 for r in rows),kind
        if not kind.startswith('barrel'):
            assert max(math.dist([0,0,0],p) for p in shifts)<.2,(kind,'translated during pure rotation')

