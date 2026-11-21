import sys, json, subprocess
out = subprocess.run([sys.executable, '-B', sys.argv[1], sys.argv[2]], capture_output=True, text=True).stdout.strip()
d = json.load(open(sys.argv[3])); n = int(out.split('overlapping the box')[1].split()[0]); d['passageBox'] = dict(boxSiteM=dict(x=[-500, 500], y=[-45, 45], z=[-5, 35]), trianglesOverlapping=n, method='exact triangle / AABB separating-axis test on every triangle')
d['volumeM3'] = dict(added=round(abs(d['volumeM3']['new']) - abs(d['volumeM3']['installed660']), 1), installed660=abs(d['volumeM3']['installed660']), new=abs(d['volumeM3']['new']), note='net change (adds minus carves)')
d['coplanar'] = json.load(open(sys.argv[4])); json.dump(d, open(sys.argv[3], 'w'), indent=1); print(d['passageBox'], d['volumeM3'])