# OCR the Pāli leaves of one Khmer Tipiṭaka volume line by line (siliconwat/khmer-pali-ocr, psm 13), resumable.
import sys,subprocess,os,json,tempfile,re
import numpy as np
from PIL import Image
v=sys.argv[1]; pages=sys.argv[2] if len(sys.argv)>2 else None
pdf=f'/home/user/src/kmscan/b{v}.pdf'; out=f'/home/user/src/kmocr/lines-{v}'+os.environ.get('KMSUF','')+(('-'+sys.argv[3]) if len(sys.argv)>3 else '')+'.jsonl'
TD='/home/user/src/kmmodel'; MODEL=os.environ.get('KMMODEL','khm-pali-cc0'); DPI=400  # A/B 20.12 on SN 22.59: cc0@400 90% words, 91.5% chars incl. heads
KH=re.compile(r'ទាំងឡាយ|ម្នាល|របស់|ដែល|ហើយ|ព្រះមានព្រះភាគ')
def lines_of(img):
    a=np.asarray(img.convert('L'))<128
    h=a.shape[0]; rows=a.sum(1); thr=max(3,a.shape[1]*0.004)
    bands=[];s=None
    for y in range(h):
        if rows[y]>thr and s is None: s=y
        elif rows[y]<=thr and s is not None:
            if y-s>0: bands.append([s,y])
            s=None
    if s is not None and h-s>0: bands.append([s,h])
    # merge bands separated by tiny gaps (stacked vowels / subscripts)
    m=[]
    for b in bands:
        if m and b[0]-m[-1][1]<22: m[-1][1]=b[1]
        else: m.append(b)
    if m:  # split bands much taller than the median at the thinnest row
        med=sorted(b[1]-b[0] for b in m)[len(m)//2]; out=[]
        for s,e in m:
            if e-s>2.2*med:
                mid=s+int(med*0.6)+int(np.argmin(rows[s+int(med*0.6):e-int(med*0.6)]))
                out+= [[s,mid],[mid,e]]
            else: out.append([s,e])
        m=out
    return m
def ocr_page(p,d):
    subprocess.run(['pdftoppm','-f',str(p),'-l',str(p),'-r',str(DPI),'-gray',pdf,d+'/p'],check=True)
    f=d+'/'+[x for x in os.listdir(d) if x.startswith('p') and x.endswith('.pgm')][0]
    img=Image.open(f); os.remove(f)
    k=DPI/300; small=img.resize((int(img.width/k),int(img.height/k)))  # line finder tuned at 300 dpi
    names=[]
    for i,(s,e) in enumerate(lines_of(small)):
        n=f'{d}/l{i:03d}.png'; img.crop((0,int(max(0,s-6)*k),img.width,int(min(small.height,e+6)*k))).save(n); names.append(n)
    if not names: return ''
    open(d+'/list.txt','w').write('\n'.join(names)+'\n')
    r=subprocess.run(['tesseract',d+'/list.txt','-','--tessdata-dir',TD,'-l',MODEL,'--psm','13','-c','load_system_dawg=0','-c','load_freq_dawg=0'],capture_output=True,text=True)
    for n in names: os.remove(n)
    return '\n'.join(x.strip() for x in r.stdout.replace('\f','\n').split('\n') if x.strip())
n=int([l.split()[1] for l in subprocess.check_output(['pdfinfo',pdf],text=True).splitlines() if l.startswith('Pages:')][0])
todo=range(1,n+1) if not pages else [int(x) for x in pages.split(',')]
done=set()
if os.path.exists(out): done={json.loads(l)['pdf_page'] for l in open(out)}
with open(out,'a') as o, tempfile.TemporaryDirectory() as d:
    for p in todo:
        if p in done: continue
        t=ocr_page(p,d)
        o.write(json.dumps({'volume':int(v),'pdf_page':p,'khmer_leaf':len(KH.findall(t))>3,'text':t},ensure_ascii=False)+'\n'); o.flush()
