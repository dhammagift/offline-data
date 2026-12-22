import sys,json,subprocess,re
v=sys.argv[1]; pdf=f'/home/user/src/kmscan/b{v}.pdf'
KH=re.compile(r'ទាំងឡាយ|ម្នាល|របស់|ដែល|ហើយ|ព្រះមានព្រះភាគ')
score={0:0,1:0}
for p in range(40,52):
    t=subprocess.run(f"pdftoppm -f {p} -l {p} -r 150 -gray {pdf} | tesseract - - --tessdata-dir /home/user/src/kmmodel -l khm-pali --psm 6",shell=True,capture_output=True,text=True).stdout
    score[p%2]+=len(KH.findall(t))
print(0 if score[0]<score[1] else 1)  # Pali leaf = the parity with fewer Khmer-language words
