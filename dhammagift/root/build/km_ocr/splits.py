"""splits.py: pairs (last word of an OCR line, first word of the next) that the print has as one hyphenated word:
the joined form stands in the same segment of the other editions and the two parts do not stand there as two words.
usage: splits.py TOKENS_AFTER_JSON (apply.py's third argument) KM_SN22_DIR (a build of them)"""
import json,glob,re,os,collections,sys
W=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','pli')
def norm(w):
  w=re.sub(r'[^a-zāīūṭḍṇñṅḷṃṁ]','',w.lower()).replace('ṁ','ṃ')
  return re.sub(r'([kgcjṭḍtdpbmnyrlvs])\1',r'\1',w)
t=json.load(open(sys.argv[1]))
P=[p for p in sorted(t,key=int) if int(p)<=716]
seq=[(p,i,x[0],(p,x[4])) for p in P for i,x in enumerate(t[p]) if x[0]]
pairs=[]
for a,b in zip(seq,seq[1:]):
  if a[3]==b[3]: continue
  wa,wb=a[2].split()[-1],b[2].split()[0]
  if re.search(r'[.\]\)]$',wa) or not re.search(r'[a-zā]',wb) or not re.search(r'[a-zā]',wa): continue
  pairs.append((a,b,wa,wb))
# km segments and the editions' segments
segs={}
for f in glob.glob(sys.argv[2]+'/*.json'):
  sid=os.path.basename(f).split('_')[0]
  km=json.load(open(f)); eds=[]
  for e in ('mso','my','th','bjt'):
    g=f'{W}/{e}/sutta/sn/sn22/{sid}_root-pli-{e}.json'
    if os.path.exists(g): eds.append(json.load(open(g)))
  for k,v in km.items(): segs[k]=(v,[ed.get(k,'') for ed in eds])
out=[]
for a,b,wa,wb in pairs:
  j=norm(wa+wb); yes=no=0
  for k,(v,ed) in segs.items():
    ws=v.split()
    for x in range(len(ws)-1):
      if ws[x]==wa and ws[x+1]==wb:
        for e in ed:
          en=[norm(w) for w in e.split()]
          if j in en: yes+=1
          elif any(en[y]==norm(wa) and en[y+1]==norm(wb) for y in range(len(en)-1)): no+=1
  if yes and not no: out.append((a[0],a[1],wa,b[0],b[1],wb,yes))
for x in out: print(*x)
print(len(out))
