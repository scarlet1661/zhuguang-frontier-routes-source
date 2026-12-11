"""Verify the isolated ceiling comparisons against the same Shipping client and mounted inputs."""
import json
import sys
from materials_drape1063_review import comparison
from accept1038 import root, read, sha, take

original, author, revised = sys.argv[1:]
assert author == original+'69A' and revised == author+'69B'
base = read(root/author/'retained-corners.json')
finish = read(root/revised/'retained-corners.json')
assert len(base['added'])==23 and len(base['removed'])==2 and not base['changed']
assert not finish['added'] and not finish['removed']
assert set(finish['changed'])=={'H24 | Alcove nozzle | nozzle guard','H24 | Alcove nozzle | nozzle rose, two halves'}
trials=[('alcove69',original),('alcove69',author),('alcove69return',author),('alcove69return',revised)]
prev=None
for tag,z in trials:
    p, views, client, _ = take(tag,z)
    if prev is not None:
        assert prev==(client,views)
    prev=(client,views)
    mounted=read(p/'mounted.json')['before']
    files=read(root/z/'cooked.json')['files']
    for name,h in files.items():
        assert sha(root/z/'pack'/name)==h
        hits=[v for k,v in mounted.items() if k.endswith('/'+name)]
        assert hits==[h]
assert len(views)==5
rows=[('alcove-up',(0,260,1920,1000),(150,435,1770,880),'入口下方仰看 · 左右检修盖、中央原盖与灯槽。'),
      ('detector-near',(0,0,1920,1080),(420,70,1505,991),'烟感近景 · 看遮光裙下的进气缝与指示点。'),
      ('nozzle-near',(0,0,1920,1080),(455,0,1510,1075),'喷头近景 · 看保护笼、分体饰环和中央阀头。')]
comparison('alcove69-final','alcove69',original,revised,rows,'alcove69return','改后 · 相同机位，更新装配与门面反光')
comparison('alcove69-finishes','alcove69return',author,revised,
           [rows[0],rows[2]],'alcove69return','改后 · 同光，仅饰环、护笼及两颗螺钉变化')
