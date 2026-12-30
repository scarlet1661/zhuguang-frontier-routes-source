"""A receipt view over local dock transactions. There are no client-supplied credits."""
from __future__ import annotations

import sqlite3


class Arrivals:
    def __init__(self, quay):
        self.q = quay
        self.sql = quay.db.execute
        # Internal ticket keys never leave SQLite. Sequence numbers identify a
        # handover on the public board without disclosing a pilot or a credential.
        created = self.sql("SELECT 1 FROM sqlite_master WHERE type='table' AND name='quay_arrivals'").fetchone()
        self.sql("""CREATE TABLE IF NOT EXISTS quay_arrivals(
            seq INTEGER PRIMARY KEY, source TEXT NOT NULL, ref TEXT NOT NULL, owner TEXT NOT NULL,
            port TEXT NOT NULL, good TEXT NOT NULL, shift INTEGER, qty INTEGER NOT NULL,
            upto INTEGER NOT NULL, rack INTEGER, before INTEGER, filled INTEGER NOT NULL DEFAULT 0,
            CHECK(qty>0 AND upto>=qty AND (rack IS NULL OR rack BETWEEN 0 AND qty)),
            UNIQUE(source,ref,upto))""")
        self.sql("CREATE INDEX IF NOT EXISTS arrival_site ON quay_arrivals(port,seq)")
        self.sql("CREATE INDEX IF NOT EXISTS arrival_owner ON quay_arrivals(port,owner,seq)")
        self.sql("CREATE UNIQUE INDEX IF NOT EXISTS arrival_fill ON quay_arrivals(port,good,shift) WHERE filled=1")
        if not created:
            # Older saves have confirmed cumulative handling but no reliable
            # ordering, historic rack or split. Do not retroactively award a first.
            self.sql("""INSERT INTO quay_arrivals(source,ref,owner,port,good,qty,upto)
                SELECT 'hold',receipt,pilot||'@'||target,target,good,posted,posted
                FROM quay_cargo WHERE posted>0 AND receipt IS NOT NULL ORDER BY rowid""")

    def record(self, source, ref, owner, port, good, qty, upto, rack, before):
        if not self.q.db.in_transaction or self.q.row(port,good)[0] != before+rack:
            raise sqlite3.IntegrityError("uncommitted arrival")
        shift = self.sql("SELECT turn FROM quay_clock WHERE singleton=1").fetchone()[0]
        # Only the incoming feed threshold. Other stock or a blocked output
        # shelf can still prevent the next run. This is never a production claim.
        required = {("haven","ore"):2, ("mine_surface","parts"):1}.get((port,good),0)
        first = before < required <= before+rack and not self.sql(
            "SELECT 1 FROM quay_arrivals WHERE port=? AND good=? AND shift=? AND filled=1",
            (port,good,shift)).fetchone()
        self.sql("""INSERT INTO quay_arrivals(source,ref,owner,port,good,shift,qty,upto,rack,before,filled)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                 (source,ref,owner,port,good,shift,qty,upto,rack,before,int(first)))

    def page(self, pilot, port, query):
        # Query only in response to a docked request. Never attach a growing
        # ledger to the ordinary heartbeat, or accept an owner ID from a client.
        if type(query) is not dict or set(query) != {"before","mine"}:
            return
        cursor, mine = query["before"], query["mine"]
        if type(cursor) is not int or not 0 <= cursor < 2**31 or type(mine) is not bool:
            return
        account = pilot+"@"+port
        keys = (port, cursor or 2**63-1)
        cond = "port=? AND seq<?"
        if mine:
            cond += " AND owner=?"
            keys += (account,)
        pieces = self.sql("SELECT seq,source,ref,owner,good,shift,qty,upto,rack,before,filled "
                          "FROM quay_arrivals WHERE "+cond+" ORDER BY seq DESC LIMIT 4",keys).fetchall()
        entries = []
        for seq, kind, key, actor, good, shift, qty, upto, rack, old, filled in pieces[:3]:
            number, total = self.sql("SELECT min(seq),max(upto) FROM quay_arrivals WHERE source=? AND ref=?",
                                     (kind,key)).fetchone()
            item = dict(seq=seq, ticket=number, kind=kind, mine=actor==account, good=good, qty=qty,
                        upto=upto, total=total, legacy=shift is None)
            if shift is not None:
                item.update(shift=shift, before=old, after=old+rack, workshop=qty-rack, filled=bool(filled))
            entries.append(item)
        return dict(before=cursor, mine=mine, entries=entries,
                    earlier=pieces[2][0] if len(pieces)>3 else 0)
