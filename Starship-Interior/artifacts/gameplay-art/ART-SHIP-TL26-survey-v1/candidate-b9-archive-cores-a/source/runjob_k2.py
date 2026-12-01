# TL26 helm seat B8 formal material A (Claude): run a t3 Blender script through run_bl.ps1: python runjob_t3.py <script> <log name> <out dir> <args...>
# The script gets <staging-p0> <args...>; the log goes to <out dir>/log_<log name>.txt.
import sys, os, json, subprocess
H = os.path.dirname(os.path.abspath(__file__)); P0 = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1\staging-p0'
job = {'script': os.path.join(H, sys.argv[1]), 'log': os.path.join(sys.argv[3], 'log_%s.txt' % sys.argv[2]), 'tag': 'K2_', 'args': [P0] + sys.argv[4:]}
jp = os.path.join(H, 'job_%s.json' % sys.argv[2]); json.dump(job, open(jp, 'w', encoding='utf-8'), ensure_ascii=False)
r = subprocess.run([sys.executable, '-B', os.path.join(os.path.dirname(H), 'runbl.py'), jp], capture_output=True, text=True, encoding='utf-8', errors='replace'); print(r.stdout[-3000:], r.stderr[-2000:]); os.remove(jp)
