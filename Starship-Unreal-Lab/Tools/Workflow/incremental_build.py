"""Preserve the last ordinary build across the shared host's required rollback.

UBT still runs on every build. Only identical input bytes regain their previous
mtime. A different build using the host invalidates this optimization.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil


def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def times(path):
    s = path.stat()
    return (s.st_atime_ns, s.st_mtime_ns)


def restore_input(path, data, stamp):
    if data is None:
        path.unlink(missing_ok=True)
    else:
        if not path.exists() or path.read_bytes() != data:
            path.write_bytes(data)
        os.utime(path, ns=stamp)


class OrdinaryCache:
    def __init__(self, host, root, products):
        self.host, self.root = Path(host).resolve(), Path(root).resolve()
        self.products = tuple(Path(p) for p in products)
        self.product_names = {self.relative(p) for p in self.products}
        self.previous = {}
        self.report = dict(reusedInputTimes=0, newInputTimes=0, restoredProducts=0,
                           ubtAlwaysRuns=True, cacheReason='first-build')
        manifest = self.root / 'last-success.json'
        if manifest.exists():
            prior = json.loads(manifest.read_text('utf-8'))
            if prior['host'] != str(self.host):
                raise ValueError('Ordinary cache belongs to another build host')
            if prior['buildState'] != self.build_state():
                self.report['cacheReason'] = 'another-build-changed-intermediates'
            elif set(prior['products']) != self.product_names:
                self.report['cacheReason'] = 'build-product-set-changed'
            else:
                for rel, row in prior['products'].items():
                    p = self.cache_product(rel)
                    if not p.is_file() or digest(p) != row['sha256']:
                        raise ValueError('Ordinary cached build product changed: ' + rel)
                self.previous = prior
                self.report['cacheReason'] = 'verified-last-success'

    def relative(self, path):
        path = Path(path)
        if path.is_symlink() or not path.resolve().is_relative_to(self.host):
            raise ValueError('Build input outside isolated host')
        return path.relative_to(self.host).as_posix()

    def cache_product(self, rel):
        if rel not in self.product_names:
            raise ValueError('Unlisted Shipping product')
        p = self.root / 'products' / rel
        if p.is_symlink() or not p.resolve().is_relative_to(self.root):
            raise ValueError('Cache product escapes cache root')
        return p

    def build_state(self):
        # Do not enumerate Saved or any PlayerData. Stat changes are a cache
        # invalidation signal; product authenticity is checked by SHA above.
        result = {}
        for rel in ('Intermediate/Build', 'Plugins/WayfarerRuntime/Intermediate/Build',
                    'Binaries/Win64', 'Plugins/WayfarerRuntime/Binaries/Win64'):
            for p in sorted((self.host / rel).rglob('*')):
                if p.is_file():
                    name = self.relative(p)
                    if name not in self.product_names:
                        s = p.stat()
                        result[name] = [s.st_size, s.st_mtime_ns]
        return result

    def apply(self, changes):
        self.input_paths = tuple(changes)
        for p, data in changes.items():
            rel = self.relative(p)
            p.parent.mkdir(parents=True, exist_ok=True)
            if not p.exists() or p.read_bytes() != data:
                p.write_bytes(data)
            old = self.previous.get('inputs', {}).get(rel)
            if old and old['sha256'] == hashlib.sha256(data).hexdigest():
                os.utime(p, ns=(p.stat().st_atime_ns, old['mtimeNs']))
                self.report['reusedInputTimes'] += 1
            else:
                # A cold/invalidated cache must not accept an object left by a
                # different build just because rollback restored older times.
                os.utime(p, None)
                self.report['newInputTimes'] += 1
        for p in self.products:
            rel = self.relative(p)
            row = self.previous.get('products', {}).get(rel)
            if row:
                shutil.copy2(self.cache_product(rel), p)
                os.utime(p, ns=(p.stat().st_atime_ns, row['mtimeNs']))
                self.report['restoredProducts'] += 1

    def commit(self):
        """Call only after a successful real build, before host rollback."""
        self.root.mkdir(parents=True, exist_ok=True)
        inputs = {self.relative(p): dict(sha256=digest(p), mtimeNs=p.stat().st_mtime_ns)
                  for p in self.input_paths}
        products = {}
        for p in self.products:
            rel = self.relative(p)
            row = dict(sha256=digest(p), mtimeNs=p.stat().st_mtime_ns)
            target = self.cache_product(rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists() or digest(target) != row['sha256']:
                temp = target.with_name(target.name + '.new')
                shutil.copy2(p, temp)
                if digest(temp) != row['sha256']:
                    raise IOError('Cached Shipping product copy mismatch')
                os.replace(temp, target)
            products[rel] = row
        value = dict(host=str(self.host), inputs=inputs, products=products,
                     buildState=self.build_state())
        target = self.root / 'last-success.json'
        temp = target.with_suffix('.new')
        temp.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
        os.replace(temp, target)
        self.report.update(committed=True, inputCount=len(inputs), productCount=len(products),
                           productBytes=sum(p.stat().st_size for p in self.products))
        return self.report
