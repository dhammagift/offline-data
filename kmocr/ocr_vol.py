# OCR one Khmer Tipitaka volume (Bedok No.NNN.pdf), every page, 300 dpi, tesseract khm-pali; resumable.
import sys,subprocess,os,json,tempfile
v=sys.argv[1]; pdf=f'/home/user/src/kmscan/b{v}.pdf'; out=f'/home/user/src/kmocr/vol-{v}.jsonl'
n=int([l.split()[1] for l in subprocess.check_output(['pdfinfo',pdf],text=True).splitlines() if l.startswith('Pages:')][0])
done=set()
if os.path.exists(out): done={json.loads(l)['pdf_page'] for l in open(out)}
with open(out,'a') as o, tempfile.TemporaryDirectory() as d:
    for p in range(1,n+1):
        if p in done: continue
        subprocess.run(['pdftoppm','-f',str(p),'-l',str(p),'-r','300','-gray',pdf,d+'/p'],check=True)
        f=d+'/'+[x for x in os.listdir(d) if x.endswith('.pgm')][0]
        r=subprocess.run(['tesseract',f,'-','--tessdata-dir','/home/user/src/kmscan','-l','khm-pali','--psm','6'],capture_output=True,text=True)
        os.remove(f)
        o.write(json.dumps({'volume':int(v),'pdf_page':p,'text':r.stdout},ensure_ascii=False)+'\n'); o.flush()
