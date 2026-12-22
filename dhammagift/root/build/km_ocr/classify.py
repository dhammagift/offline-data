"""classify.py KM_DIR BOOK: each difference of km from ms, by kind (spelling, pe, other known word, unknown word), with examples."""
import json,glob,re,difflib,collections,os,sys,random
W=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','pli')
km_dir=sys.argv[1]; book=sys.argv[2]
key=lambda w: re.sub(r'[^a-zāīūṃṅñṭḍṇḷ]','',w.lower().replace('ṁ','ṃ'))
def orth(w): # spelling only: doubled consonant, ṃ/m/ṅ before a stop, y/v
  w=w.replace('ṃ','m').replace('ṅ','m').replace('ṁ','m')
  w=re.sub(r'([kgcjṭḍtdpbmnyrlvs])\1',r'\1',w)
  return w.replace('v','b').replace('ī','i').replace('ū','u')
lex=set()
for e in ('mso','my','th','bjt','pts'):
  for f in glob.glob(f'{W}/{e}/sutta/**/*.json',recursive=True):
    for v in json.load(open(f)).values():
      for w in v.split(): lex.add(orth(key(w)))
C=collections.Counter(); ex=collections.defaultdict(list); tot=0
for f in glob.glob(f'{km_dir}/*_root-pli-km.json'):
  sid=os.path.basename(f).split('_')[0]
  g=f'{W}/mso/'+f.split('/pli/km/')[1].replace('-km.json','-mso.json')
  if not os.path.exists(g): continue
  km=json.load(open(f)); ms=json.load(open(g))
  for k in ms:
    a=[key(w) for w in ms[k].split() if key(w)]; b=[key(w) for w in km.get(k,'').split() if key(w)]
    tot+=len(b)
    for op,i1,i2,j1,j2 in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
      if op=='equal': continue
      A,B=a[i1:i2],b[j1:j2]
      if orth(''.join(A))==orth(''.join(B)): c='spelling/joining'
      elif 'pe' in A+B or (op=='delete' and len(A)>2): c='pe/abbreviation (print omits or adds)'
      elif op=='insert' and all(orth(x) in lex for x in B): c='km has extra known words'
      elif op=='delete': c='ms has words km lacks'
      elif all(orth(x) in lex for x in B): c='other reading (known word)'
      else: c='unknown word (likely error)'
      C[c]+=max(len(A),len(B)); ex[c].append((k,' '.join(A),' '.join(B)))
print('km words',tot)
for c,n in C.most_common(): print(f'{n:6} {c}')
random.seed(1)
for c in ex:
  print('\n##',c)
  for x in random.sample(ex[c],min(8,len(ex[c]))): print('  ',x)
