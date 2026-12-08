import argparse,json,pathlib,sys
p=argparse.ArgumentParser();p.add_argument('--case');p.add_argument('--out');p.add_argument('--stats');p.add_argument('--cap-gb');a=p.parse_args()
pathlib.Path(a.out,a.case+'.started').write_text('started')
if a.case=='raw-status':
 import ctypes
 ctypes.windll.kernel32.ExitProcess(0xC0000005) # synthetic raw exit status, no invalid memory operation
if a.case=='missing':sys.exit(0)
d={'memory':{'capApplied':True,'processPeak':{'peakCommitMB':1.0,'peakWorkingSetMB':1.0}}}
if a.case=='empty-peak':d['memory']['processPeak']={}
if a.case=='bad-peak':d['memory']['processPeak']={'peakCommitMB':'unknown'}
if a.case=='cap-false':d['memory']['capApplied']=False
if a.case=='broken':pathlib.Path(a.stats).write_text('{broken')
else:pathlib.Path(a.stats).write_text(json.dumps(d))
