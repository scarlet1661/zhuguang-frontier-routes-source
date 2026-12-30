"""Loopback district saves: a late answer is not a receipt. All files are temporary."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import secrets
import socket
import sqlite3
import sys
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'Server'))
from district_host import running
from private_room import Remote, visiting

H = 'haven'
REV = 'district-write-test'
PENDING = (503, {'error': 'quay-saving'})


class Client:
    def __init__(self, link, key):
        self.link, self.key = link, key
        self.link.hello(key)
        code, login = link.handle('/v1/lane/join', dict(quay=1,hulls=1,carts=1), key)
        if code != 200:
            raise AssertionError(login)
        self.sid = login['session']
        self.resumed = login['checkpoint']

    @staticmethod
    def pose(at=None):
        point = [0.,0.,0.] if at is None else [float(at),600.,-480.]
        return dict(frame=H, pos=point, q=[0,0,0,1], speed=0 if at is None else 25.,
                    visible=at is not None, stage='available', serial=1,
                    flight=dict(pos=point, yaw=0, pitch=0, dock=H if at is None else ''),
                    approachRev=1, vessel='kestrel_k01', legDown=at is None, apron=[0,1,0,0])

    def report(self, n, at=None, **extra):
        req = dict(seq=n, session=self.sid, pose=self.pose(at), **extra)
        return self.link.handle('/v1/lane/position', req, self.key)

    def order(self):
        offer = self.report(1, board=True)[1]['board']['parts']
        return dict(port=H, kind='buy', good='parts', units=1, op='receipt-lost-09',
                    revision=offer['revision']), offer['ask']


class DistrictWrites(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.path = Path(root.name)/'world.sqlite'
        self.keys = [secrets.token_hex(16) for _ in range(3)]

    @contextmanager
    def start(self, count=1):
        with running(self.path,'127.0.0.1',REV,local=True) as (lane,invite), ExitStack() as clients:
            peers = [Client(clients.enter_context(visiting(invite,REV,local=True,district=True)),k)
                     for k in self.keys[:count]]
            yield (lane, *peers)

    def read(self, sql):
        with closing(sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True)) as conn:
            return conn.execute(sql).fetchall()

    def check_order(self, order, price):
        rows = self.read('SELECT op,answer FROM quay_requests')
        self.assertEqual([op for op,reply in rows], [order['op']])
        ack = json.loads(rows[0][1])
        self.assertEqual((ack['op'],ack['units'],ack['total']), (order['op'],1,price))
        self.assertEqual(self.read('SELECT ticket,units,total_cr FROM tickets'),[(ack['ticket'],1,price)])
        self.assertEqual(self.read('SELECT balance FROM quay_accounts'),[(600-price,)])
        return ack

    def test_disk_wait_preserves_connection_and_drains_before_close(self):
        with self.start() as (lane,ship):
            self.assertEqual(ship.report(1,5)[0],200)
            wire = ship.link.tls.sock
            self.assertEqual((wire.gettimeout(),Remote.timeout),(1.45,9))
            self.assertEqual(lane.db.execute('PRAGMA synchronous').fetchone()[0],2)
            # Hold SQLite itself, not the TCP connection. A second reader
            # can only see the earlier committed checkpoint at this time.
            with closing(sqlite3.connect(self.path)) as blocker:
                blocker.execute('BEGIN IMMEDIATE')
                self.assertEqual(ship.report(2,35,apronView=H), PENDING)
                self.assertEqual(json.loads(self.read('SELECT pose FROM pilots')[0][0]),ship.pose(5))
                self.assertEqual(ship.link.link,'UP')
                self.assertIs(ship.link.tls.sock,wire)
                ship.link.close()
                blocker.rollback()
        with self.start() as (_,again):
            self.assertEqual(again.resumed,again.pose(35))

    def test_report_cannot_overtake_pending_order_or_exhaust_memory(self):
        with self.start() as (lane,ship):
            order,price = ship.order()
            lane.patience = .04
            lane._limit = 3
            with lane.lock:
                self.assertEqual(ship.report(2,apronView=H),PENDING)
                self.assertEqual(ship.report(3,quayOrder=order),PENDING)
                self.assertEqual(ship.report(4,board=True),PENDING)
                self.assertEqual(ship.report(5,81),(503,{'error':'quay-busy'}))
                self.assertEqual(self.read('SELECT ticket FROM tickets'),[])
            lane.patience = 1.1
            # A subsequent position is an ordering barrier. Read the
            # ledger before sending the order again, so a retry cannot
            # hide a first attempt silently dropped as an old sequence.
            self.assertEqual(ship.report(5)[0],200)
            ack = self.check_order(order,price)
            retry = ship.report(6,quayOrder=order)[1]['quayAck']
            self.assertEqual(retry,dict(ack,duplicate=True))
            self.assertEqual(lane._queued,0)
            self.check_order(order,price)

    def test_drop_after_commit_before_reply_and_after_reply(self):
        with self.start() as (_,ship):
            order,price = ship.order()
            suppressed = []
            original = Remote.reply
            def interrupt(handler, status, body):
                if status==200 and 'quayAck' in body:
                    suppressed.append(body['quayAck'])
                    handler.close_connection = True
                    handler.connection.shutdown(socket.SHUT_RDWR)
                    return
                return original(handler,status,body)
            with patch.object(Remote,'reply',interrupt):
                self.assertEqual(ship.report(2,quayOrder=order),(503,{'error':'private-offline'}))
            ack = self.check_order(order,price)
            self.assertEqual(suppressed,[dict(ack,duplicate=False)])
        with self.start() as (_,again):
            self.assertEqual(again.resumed,again.pose())
            self.assertEqual(again.report(1,quayOrder=order)[1]['quayAck'],dict(ack,duplicate=True))
            again.link.close()
        with self.start() as (_,third):
            self.assertEqual(third.report(1,quayOrder=order)[1]['quayAck'],dict(ack,duplicate=True))
            self.check_order(order,price)

    def test_failed_operation_is_not_a_payment(self):
        with self.start() as (lane,ship):
            order,price = ship.order()
            lane.db.execute("CREATE TRIGGER refuse BEFORE INSERT ON quay_requests "
                            "BEGIN SELECT RAISE(ABORT,'test rollback'); END")
            status,reply = ship.report(2,quayOrder=order)
            self.assertEqual(status,200)  # pose alone
            self.assertNotIn('quayAck',reply)
            self.assertEqual(self.read('SELECT op FROM quay_requests'),[])
            self.assertEqual(self.read('SELECT ticket FROM tickets'),[])
            lane.db.execute("DROP TRIGGER refuse")
        with self.start() as (_,again):
            reply = again.report(1,quayOrder=order)[1]['quayAck']
            self.assertEqual(reply,dict(self.check_order(order,price),duplicate=False))

    def test_rejected_group_restores_every_pilot_and_original_sequence(self):
        with self.start(2) as (lane,left,right):
            for ship,x in ((left,10),(right,20)):
                self.assertEqual(ship.report(1,x)[0],200)
            before = self.read('SELECT id,pose FROM pilots ORDER BY id')
            lane.db.execute("CREATE TRIGGER refuse BEFORE INSERT ON pilots "
                            "WHEN json_extract(NEW.pose,'$.pos[0]')=90 "
                            "BEGIN SELECT RAISE(ABORT,'test rollback'); END")
            # The lane lock holds the commit. Wait for admission of
            # each packet, not a fixed sleep or a particular thread order.
            def admitted(n):
                until=time.monotonic()+.6
                while time.monotonic()<until:
                    with lane._line_lock:
                        if lane._queued==n:return
                    time.sleep(.001)
                self.fail('missing report at writer')
            with ThreadPoolExecutor(2) as pool:
                with lane.lock:
                    a = pool.submit(left.report,2,60,apronView=H)
                    admitted(1)
                    b = pool.submit(right.report,2,90,apronView=H,pressView=True)
                    admitted(2)
                for reply in (a,b):
                    self.assertEqual(reply.result(2),(503,{'error':'quay-storage'}))
            self.assertEqual(self.read('SELECT id,pose FROM pilots ORDER BY id'), before)
            self.assertEqual({s['seq'] for s in lane.sessions.values()},{1})
            lane.db.execute('DROP TRIGGER refuse')
            for ship,x in ((left,60),(right,90)):
                self.assertEqual(ship.report(2,x,apronView=H)[0],200)
        with self.start(2) as (_,left,right):
            self.assertEqual((left.resumed,right.resumed),(left.pose(60),right.pose(90)))


if __name__=='__main__':
    unittest.main()
