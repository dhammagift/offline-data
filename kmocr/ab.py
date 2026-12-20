import json,glob,sys,re,difflib,subprocess,os,tempfile
sys.path.insert(0,'wt-main/dhammagift/root/build'); sys.path.insert(0,'kmocr')
import km_translit as K, build_editions as B
import importlib.util
spec=importlib.util.spec_from_file_location('ol','kmocr/ocr_lines.py')
src=open('kmocr/ocr_lines.py').read().split('n=int(')[0]
ns={'__name__':'x','sys':sys}; sys.argv=['x','033']; exec(src,ns)
def words(s): return [B.norm(w) for w in B.km_line(s).split() if B.norm(w)]
hand=json.load(open(glob.glob('wt-main/dhammagift/root/pli/km/**/sn22.59_root-pli-km.json',recursive=True)[0]))
hw=[w for v in hand.values() for w in words(v)]
for model,dpi in [(m,d) for m in sys.argv_models for d in sys.argv_dpi] if False else [('khm-pali-cc0',400)]:
    ow=[]
    with tempfile.TemporaryDirectory() as d:
        for p in [312,314,316,318,320,322]:
            subprocess.run(['pdftoppm','-f',str(p),'-l',str(p),'-r',str(dpi),'-gray',ns['pdf'],d+'/p'],check=True)
            f=d+'/'+[x for x in os.listdir(d) if x.endswith('.pgm')][0]
            from PIL import Image
            img=Image.open(f); os.remove(f)
            scale=dpi/300
            names=[]
            # reuse line finder with scaled thresholds: run at 300-dpi geometry by resizing
            img3=img.resize((int(img.width/scale),int(img.height/scale))) if scale!=1 else img
            for i,(s,e) in enumerate(ns['lines_of'](img3)):
                n=f'{d}/l{i:03d}.png'; img.crop((0,int(max(0,s-6)*scale),img.width,int(min(img3.height,e+6)*scale))).save(n); names.append(n)
            open(d+'/list.txt','w').write('\n'.join(names)+'\n')
            r=subprocess.run(['tesseract',d+'/list.txt','-','--tessdata-dir','/home/user/src/kmmodel','-l',model,'--psm','13','-c','load_system_dawg=0','-c','load_freq_dawg=0'],capture_output=True,text=True)
            for n in names: os.remove(n)
            ow+=words(K.km2ro(r.stdout))
    sm=difflib.SequenceMatcher(None,hw,ow,autojunk=False); m=sum(b.size for b in sm.get_matching_blocks())
    print(model,dpi,f'{m/len(hw):.1%}',len(ow))
a=''.join(hw); b=''.join(ow)
sm=difflib.SequenceMatcher(None,a,b,autojunk=False); m=sum(x.size for x in sm.get_matching_blocks())
print('chars hand',len(a),'ocr',len(b),'char match',f'{m/len(a):.2%}')
sm=difflib.SequenceMatcher(None,hw,ow,autojunk=False)
print([(' '.join(hw[i1:i2]),' '.join(ow[j1:j2])) for op,i1,i2,j1,j2 in sm.get_opcodes() if op!='equal'][:40])
