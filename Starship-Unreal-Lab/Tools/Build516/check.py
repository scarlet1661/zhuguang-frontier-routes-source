"""Focused cache tests: stale build output, changed inputs, foreign builds, rollback."""
import json
import os
from pathlib import Path
import sys
import tempfile

L = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(L/'Tools'))
from Workflow.incremental_build import OrdinaryCache, restore_input, times


def main():
    out = L/'Automation/Evidence/Build516'
    checks = []
    with tempfile.TemporaryDirectory(prefix='cache-', dir=out) as tmp:
        host = Path(tmp)/'host'; cache = Path(tmp)/'cache'
        source = host/'Source/Sample.cpp'; rule = host/'Source/Sample.Build.cs'
        asset = host/'Content/Sample.json'; product = host/'Binaries/Win64/Sample.exe'
        obj = host/'Intermediate/Build/Sample.obj'
        for p, data in ((source,b'old source'),(rule,b'old rules'),(asset,b'old asset'),
                        (product,b'old binary'),(obj,b'old object')):
            p.parent.mkdir(parents=True, exist_ok=True);p.write_bytes(data)
        originals = {p:(p.read_bytes(),times(p)) for p in (source,rule,asset)}
        changes = {source:b'current source',rule:b'current rules',asset:b'current asset'}
        first = OrdinaryCache(host,cache,[product]);first.apply(changes)
        obj.write_bytes(b'current object');product.write_bytes(b'current binary');first.commit()
        compiled_times = {p:p.stat().st_mtime_ns for p in changes}
        for p,(data,t) in originals.items():restore_input(p,data,t)
        product.write_bytes(b'old binary')
        second = OrdinaryCache(host,cache,[product]);second.apply(changes)
        assert second.report['cacheReason']=='verified-last-success'
        assert all(p.stat().st_mtime_ns==compiled_times[p] for p in changes)
        assert product.read_bytes()==b'current binary'
        checks.append('identical effective inputs preserve times and restore current binary, not rolled-back binary')
        changed = dict(changes);changed[asset]=b'new asset'
        third = OrdinaryCache(host,cache,[product]);third.apply(changed)
        assert source.stat().st_mtime_ns==compiled_times[source] and rule.stat().st_mtime_ns==compiled_times[rule]
        assert asset.read_bytes()==b'new asset' and third.report['newInputTimes']==1
        assert asset.stat().st_mtime_ns!=compiled_times[asset]
        checks.append('asset-only edit leaves source and Build.cs compile times unchanged')
        changed[source]=b'changed source'
        fourth = OrdinaryCache(host,cache,[product]);fourth.apply(changed)
        assert source.read_bytes()==b'changed source' and fourth.report['newInputTimes']==2
        assert source.stat().st_mtime_ns!=compiled_times[source]
        checks.append('changed code cannot reclaim an old input timestamp')
        obj.write_bytes(b'foreign build output')
        fifth = OrdinaryCache(host,cache,[product]);assert not fifth.previous
        checks.append('another build invalidates timestamp and product reuse')
        fifth.apply(changes);fifth.commit()
        cached=fifth.cache_product(fifth.relative(product));cached.write_bytes(b'tampered binary')
        try:OrdinaryCache(host,cache,[product])
        except ValueError:checks.append('tampered cached executable rejected before staging')
        else:raise AssertionError('corrupt executable trusted')
        for p,(data,t) in originals.items():
            restore_input(p,data,t)
            assert p.read_bytes()==data and p.stat().st_mtime_ns==t[1]
        checks.append('host rollback preserves original bytes and original modification times')
    (out/'cache-check.json').write_text(json.dumps(dict(passed=True,checks=checks),indent=2)+'\n','utf-8')
    print('Passed',len(checks),'targeted cache checks')


if __name__=='__main__':main()
