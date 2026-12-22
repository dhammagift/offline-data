"""gap.py KM_ROOT_DIR: segments where km has far fewer words than the other editions (a line the OCR lost)"""
import json,sys,glob,os,re,statistics
W=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','pli')
def wc(s): return len([w for w in re.split(r'\s+',re.sub(r'[^\w\s]',' ',s)) if w and w!='pe'])
for f in sorted(glob.glob(sys.argv[1]+'/sn22.*_root-pli-km.json'),key=lambda x:float(re.search(r'sn22\.(\d+)',x).group(1))):
  sid=os.path.basename(f).split('_')[0]; km=json.load(open(f))
  refs=[json.load(open(g)) for e in ('mso','my','th') for g in [f'{W}/{e}/sutta/sn/sn22/{sid}_root-pli-{e}.json'] if os.path.exists(g)]
  for k in km:
    r=[wc(x.get(k,'')) for x in refs if x.get(k)]
    if not r: continue
    m=statistics.median(r); n=wc(km[k])
    if m>=8 and n< 0.6*m: print(sid,k,n,m,km[k][:80])
