"""T0030. Replay only the end of a real synthetic trip, through the normal menu and keys."""
import json, re, sqlite3, sys, time, uuid
from contextlib import closing
from dock_trial305 import Trial, checkpoint, menu, open_save, blake3
from slot_trial333 import version, Cockpit, OUT, SLOT, load, store, digest, flat


def guard(ticket):
    path = OUT.parents[1] / 'HarborDesk/desk.sqlite3'
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro', uri=True, timeout=3)) as db:
        assert db.execute("SELECT 1 FROM dispatch WHERE id=? AND active=1 AND phase='running'", (ticket,)).fetchone()
        assert db.execute("SELECT id FROM tasks WHERE state='W'").fetchall() == [('T0030',)]
    assert not (OUT.parents[1] / 'stop-shipping-acceptance').exists()


def receipt(data):
    rows = [x for x in data['economy']['ledger'] if x['kind'] == 'contract']
    assert data['credits'] == 1130 and data['paid'] == ['BR-001']
    assert len(rows) == 1 and (rows[0]['id'], rows[0]['delta']) == ('BR-001', 1130)
    return rows[0]


class Berth(Trial):
    def __init__(self, c, ticket):
        super().__init__(c)
        self.ticket, self.next_check = ticket, 0
        self.bill, self.presses = None, []
        c.deferred['presses.json'] = self.presses

    def pause(self, n):
        stop = time.monotonic()+n
        while time.monotonic() < stop:
            if time.monotonic() >= self.next_check:
                guard(self.ticket)
                self.next_check = time.monotonic()+.5
            self.c.check()
            time.sleep(max(0, min(.18, stop-time.monotonic())))

    def wait(self, test, reason, seconds=8):
        stop = time.monotonic()+seconds
        while time.monotonic() < stop:
            if test(self.c.latest):
                return self.c.latest
            self.pause(.035)
        raise TimeoutError((reason, menu(self.c.latest)))

    def mark(self, name, photo=False):
        guard(self.ticket)
        s = super().mark(name, photo)
        line = self.record[name]
        line.update(words=s['words'], messages=s.get('message'), speed=s['speed'])
        if self.bill:
            assert receipt(s['data']) == self.bill
        return s

    def key_test(self, name, leave=False):
        before = self.pull()
        assert before['busy'] != leave and before['dock']=='relay' and not before['move']
        self.c.key('C')
        self.presses.append(dict(test=name, time=before['time'], pending=before['pending'],
                                 busy=before['busy'], returning=before['returning']))
        if leave:
            self.wait(lambda a: a['move'] and not a['dock'], 'leave after fresh input', 9)
        self.pause(.27)
        s = self.mark(name, not leave)
        assert s['sit'] and bool(s['move']) == leave
        if not leave:
            assert s['busy'] and s['dock']=='relay'
        return s

    def run(self):
        s = open_save(self)
        assert s['stage']=='rendezvous' and s['dock']=='relay' and s['sit'] and not s['busy']
        assert not s['credits'] and not s['data']['paid']
        if not any(x.startswith('交付并卸货') for x in menu(s)):
            self.hit('F3')
        self.hit('交付并卸货', .64)
        self.bill = receipt(self.pull()['data'])
        s = self.mark('paid', True)
        assert s['busy'] and s['pending']==12 and s['slot']==self.volume
        self.hit('F2')
        choices = menu(self.pull())
        if any(x.startswith('账本') for x in choices):
            self.hit('账本')
            self.mark('books', True)
        self.hit('F3')
        self.until(lambda s:s['busy'] and s['pending']==4, 40)
        a = self.key_test('onboard')
        assert a['slot']==[0,4,0,0,0] and a['pending']==4 and a['stock']==[8,0,0,0,0]
        self.until(lambda s:s['busy'] and not s['pending'] and s['returning'], 45)
        self.pause(.55)
        self.mark('returning')
        # Ask again when the last shipment is in the receiver's warehouse. The cart is still moving.
        end = time.monotonic()+10
        while True:
            sample = self.pull()
            if sample['returning'] and '已入库12U' in flat(sample):
                break
            if not sample['busy'] or time.monotonic()>end:
                raise AssertionError((sample['returning'], sample['words']))
            self.pause(.075)
        b = self.key_test('return')
        assert b['returning'] and not any(b['slot']) and b['stock']==self.volume and not b['pending']
        self.until(lambda s:not s['busy'], 18)
        # Old refusals must expire as soon as the obstruction does, without replaying either key.
        clear = self.mark('clear')
        self.pause(1.05)
        c = self.mark('parked', True)
        for state in (clear, c):
            assert not state['move'] and state['dock']=='relay' and not state['busy'] and not any(state['slot'])
        assert '空船启航' in flat(c)
        self.key_test('launched', True)
        if self.c.version!='crossing377':
            assert '货还没卸完' in flat(a) and '等待货物上架' not in flat(a)
            assert '搬运车归位' in flat(b) and '货还没卸完' not in flat(b)
            assert all(w not in flat(c) for w in ('搬运车归位','货还没卸完'))
        for k in list(self.c.deferred):
            if k.startswith('state-'):
                del self.c.deferred[k]


def trial(n, ticket):
    if not __debug__ or not re.fullmatch('[0-9]{3}',n):
        raise ValueError('active checks and version required')
    guard(ticket)
    v, source = version(n)
    tag = 'berth'+n+'-'+uuid.uuid4().hex[:6]
    assert not (OUT/'profiles'/tag).exists()
    print(tag, flush=True)
    c = Cockpit(v, tag, tag, 720, 4, timeout=205)
    checkpoint(c, 'unload')
    with c:
        t = Berth(c, ticket)
        t.run()
    guard(ticket)
    stop = load(c.target/'end.json')
    assert stop['exit']==0 and stop['normalWindowChecks'] and not stop['exception'] and not stop['closeTimeout']
    assert stop['ack']==stop['requested'] and not c.settings['osInput'] and not c.settings['screenCaptured']
    assert [e['value'] for e in c.timeline if e.get('op')=='key']==['C']*3
    saved = load(c.user/SLOT)
    assert blake3(saved['payload'].encode()).hexdigest()==saved['blake3']
    assert receipt(json.loads(saved['payload']))==t.bill
    store(c.target/'verified.json',dict(game=source, tag=tag, checkpoint=load(c.target/'origin.json'),
        actionHash=digest(c.target/'events.json'), statesHash=digest(c.target/'attempts.json'),
        presses=t.presses, singleReceipt=t.bill, saved=digest(c.user/SLOT), billed=1130,
        checks=stop['normalWindowChecks'], players=0, assisted=True))
    print('verified',tag,flush=True)


def test_books(n, ticket):
    """The old paired checkpoint predates district time. A real current-format ledger is needed here."""
    if not __debug__ or not re.fullmatch('[0-9]{3}', n):
        raise ValueError('version and live checks required')
    guard(ticket)
    v, source = version(n)
    tag = 'shift'+n+'-'+uuid.uuid4().hex[:6]
    assert not (OUT/'profiles'/tag).exists()
    src = OUT/'profiles'/'cross377-f405ec'/SLOT
    signature = load(OUT/'tests/cross377-570828/file.json')['sha256']
    assert signature == '2abd2d9001d91886a71bfe8de85515bd0172cd2d2fdbea5a2cc348e61f203a22'
    assert src.resolve()==src and src.stat().st_nlink==1 and digest(src)==signature
    archive = load(src)
    assert archive['blake3'] == blake3(archive['payload'].encode()).hexdigest()
    original = json.loads(archive['payload'])
    bill = receipt(original)
    assert original['contract_terms']['instance']=='BR-002' and original['state_schema']==27
    ledger = original['economy']['ledger']
    moves = [(x['kind'], x.get('through')) for x in ledger if x['kind'] in ('district_shift','contract')]
    assert moves == [('district_shift',1), ('contract',None)]
    print(tag, flush=True)
    guard(ticket)
    c = Cockpit(v, tag, tag, 720, 3, timeout=169)
    target = c.user/SLOT
    assert not any(c.user.iterdir()) and target.resolve()==target
    target.parent.mkdir(parents=True)
    with target.open('xb') as f:
        f.write(src.read_bytes())
    assert digest(target)==signature and target.stat().st_nlink==1
    with c:
        t = Berth(c, ticket)
        t.bill = bill
        s = open_save(t)
        assert s['dock']=='relay' and s['stage']=='loading' and s['data']['contract_terms']['instance']=='BR-002'
        t.hit('F2')
        t.hit('账本')
        b = t.mark('book', True)
        t.hit('展开历史流水')
        h = t.mark('history', True)
        assert '到账第1班' in flat(b) and 'BR-001' in flat(b)
        assert '收起历史流水' in flat(h) and flat(h).count('第1班') > flat(b).count('第1班')
        t.hit('收起历史流水')
        t.hit('F1')
        off = t.mark('close')
        assert off['dock']=='relay' and not off['move'] and not off['busy']
    guard(ticket)
    end = load(c.target/'end.json')
    assert not end['exit'] and end['normalWindowChecks'] and not end['exception'] and not end['closeTimeout']
    assert not c.settings['osInput'] and not c.settings['screenCaptured'] and end['ack']==end['requested']
    saved = load(target)
    assert digest(src)==signature and blake3(saved['payload'].encode()).hexdigest()==saved['blake3']
    assert receipt(json.loads(saved['payload']))==bill
    store(c.target/'verified.json',dict(tag=tag, game=source, source=signature, bill=bill, watch=1,
          checks=end['normalWindowChecks'], assisted=True, players=0))
    print('verified',tag,flush=True)


if __name__=='__main__':
    if sys.argv[-1]=='--books':
        test_books(*sys.argv[1:-1])
    else:
        trial(*sys.argv[1:])
