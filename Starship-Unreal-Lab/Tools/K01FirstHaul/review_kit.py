"""Acquire only the third-party files the read-only stand needs. No install scripts."""
import hashlib,base64,tarfile,io,urllib.request
from isolate import OUT
V='0.180.0'
SRC='https://registry.npmjs.org/three/-/three-'+V+'.tgz'
PIN='o+qycAMZrh+TsE01GqWUxUIKR1AL0S8pq7zDkYOQw8GqfX8b8VoCKYUoHbhiX5j+7hr8XsuHDVU6+gkQJQKg9w=='
FILES={'LICENSE':'LICENSE','core':'build/three.core.min.js','three':'build/three.module.min.js',
       'orbit':'examples/jsm/controls/OrbitControls.js',
       'gltf':'examples/jsm/loaders/GLTFLoader.js',
       'geom':'examples/jsm/utils/BufferGeometryUtils.js'}
KIT=OUT/('three-r'+V)
def fetch():
    if KIT.resolve()!=KIT:raise ValueError(KIT)
    KIT.mkdir(exist_ok=True)
    with urllib.request.urlopen(SRC,timeout=35) as q:
        if q.url!=SRC:raise RuntimeError(q.url)
        blob=q.read(25*1024*1024)
    if hashlib.sha512(blob).digest()!=base64.b64decode(PIN):raise RuntimeError('Unexpected npm digest')
    with tarfile.open(mode='r:gz',fileobj=io.BytesIO(blob)) as t:
        for key,rel in FILES.items():
            m=t.getmember('package/'+rel)
            assert m.isreg() and m.size<3*1024*1024
            b=t.extractfile(m).read()
            f=KIT/(key+'.txt')
            if f.resolve()!=f:raise RuntimeError(f)
            if not f.exists() or b!=f.read_bytes():f.write_bytes(b)
            print(key,len(b),hashlib.sha256(b).hexdigest())
if __name__=='__main__':fetch()
