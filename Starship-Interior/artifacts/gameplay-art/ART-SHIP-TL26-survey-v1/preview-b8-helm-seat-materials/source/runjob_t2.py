# TL26 helm seat B8 material previews (Claude): run t2_build_bl.py through run_bl.ps1: python runjob_t2.py <log name> <pieces.npz> <out dir> <tag> <mode> [shots.json]
import sys, os, json, subprocess
H = os.path.dirname(os.path.abspath(__file__)); P0 = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1\staging-p0'
job = {'script': os.path.join(H, 't2_build_bl.py'), 'log': os.path.join(sys.argv[3], 'log_%s.txt' % sys.argv[1]), 'tag': 'T2_', 'args': [P0] + sys.argv[2:]}
jp = os.path.join(H, 'job_%s.json' % sys.argv[1]); json.dump(job, open(jp, 'w', encoding='utf-8'), ensure_ascii=False)
r = subprocess.run([sys.executable, '-B', os.path.join(os.path.dirname(H), 'runbl.py'), jp], capture_output=True, text=True, encoding='utf-8', errors='replace'); print(r.stdout[-3000:], r.stderr[-2000:]); os.remove(jp)
