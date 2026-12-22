"""Sheets of narrow scan crops around disputed words, 40 a sheet (2 columns), to read by eye.
The crop is centred where the word stands in its OCR line; a word near the line's end gets the next line's start
beside it (after " | "), for a word hyphenated across the break.
usage: sheet2.py RUN_DIR VOL OUT_PREFIX  -> OUT_PREFIX_NN.png and OUT_PREFIX.tsv (id, page, ti, word)"""
import sys, csv, re, subprocess, tempfile, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

run, vol, pre = sys.argv[1:4]
src = open(os.path.dirname(os.path.abspath(__file__)) + '/ocr_lines.py').read()
ns = {'np': np}
exec('import numpy as np\ndef lines_of' + src.split('def lines_of')[1].split('def ocr_page')[0], ns)
lines_of = ns['lines_of']
tok = json.load(open(f'{run}/tokens.json', encoding='utf-8'))
rows = list(csv.DictReader(open(f'{run}/disputed.tsv', encoding='utf-8'), delimiter='\t'))
rows = [r for r in rows if r['page'] not in ('', 'None')]
pdf = f'/home/user/src/kmscan/b{vol}.pdf'
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
CW, PER = 740, 40
cache = {}


def page(p, d):
    if p not in cache:
        cache.clear()
        subprocess.run(['pdftoppm', '-f', str(p), '-l', str(p), '-r', '300', '-gray', pdf, d + '/p'], check=True)
        f = d + '/' + [x for x in os.listdir(d) if x.endswith('.pgm')][0]
        img = Image.open(f).copy(); os.remove(f)
        cache[p] = (img, lines_of(img))
    return cache[p]


def band(img, s, e):
    a = np.asarray(img.crop((0, s, img.width, e)).convert('L')) < 128
    cols = np.where(a.sum(0) > 0)[0]
    return (cols[0], cols[-1]) if len(cols) else (0, img.width)


cells = []
with tempfile.TemporaryDirectory() as d:
    for r in rows:
        p, ti = int(r['page']), int(r['ti'])
        t = tok[str(p)]
        ln = t[ti][4]
        same = [x for x in t if x[4] == ln]
        k = [i for i, x in enumerate(t) if x[4] == ln].index(ti)
        before = sum(len(x[0]) + 1 for x in same[:k])
        total = sum(len(x[0]) + 1 for x in same)
        frac = (before + len(t[ti][0]) / 2) / max(total, 1)
        img, ls = page(p, d)
        if ln >= len(ls):
            continue
        s, e = ls[ln]
        x0, x1 = band(img, s, e)
        w = x1 - x0
        cx = x0 + frac * w
        half = 0.22 * w
        a, b = int(max(x0 - 10, cx - half)), int(min(x1 + 10, cx + half))
        c = img.crop((a, max(0, s - 6), b, min(img.height, e + 6)))
        if frac > 0.72 and ln + 1 < len(ls):
            s2, e2 = ls[ln + 1]
            n0, n1 = band(img, s2, e2)
            c2 = img.crop((n0 - 6, max(0, s2 - 6), int(n0 + 0.25 * (n1 - n0)), min(img.height, e2 + 6)))
            h = max(c.height, c2.height)
            m = Image.new('L', (c.width + 40 + c2.width, h), 255)
            m.paste(c, (0, 0)); m.paste(c2, (c.width + 40, 0))
            ImageDraw.Draw(m).text((c.width + 12, h // 2 - 12), '|', fill=0, font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 28))
            c = m
        if c.width > CW:
            c = c.resize((CW, int(c.height * CW / c.width)))
        cells.append((r, ti, c))
idx = open(f'{pre}.tsv', 'w', encoding='utf-8')
idx.write('id\tpage\tti\tword\tfile\tkey\n')
for sh in range(0, len(cells), PER):
    part = cells[sh:sh + PER]
    rows_h = [max((c.height for _, _, c in part[i:i + 2]), default=0) + 22 for i in range(0, len(part), 2)]
    S = Image.new('L', (2 * CW + 30, sum(rows_h)), 255)
    dr = ImageDraw.Draw(S)
    y = 0
    for i in range(0, len(part), 2):
        for j, (r, ti, c) in enumerate(part[i:i + 2]):
            n = sh + i + j
            x = j * (CW + 30)
            dr.text((x, y), f'#{n}  ocr: {r["word"]}', fill=0, font=font)
            S.paste(c, (x, y + 20))
            idx.write(f'{n}\t{r["page"]}\t{ti}\t{r["word"]}\t{r["file"]}\t{r["key"]}\n')
        y += rows_h[i // 2]
    S.save(f'{pre}_{sh // PER:02d}.png')
print(len(cells), 'cells', (len(cells) + PER - 1) // PER, 'sheets')
