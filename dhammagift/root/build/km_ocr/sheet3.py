"""Sheets for a second reading: the whole scan line of each word with the lines above and below, and under it the
OCR line with the word in [[ ]]. 12 a sheet.
usage: sheet3.py RUN_DIR VOL TARGETS_TSV(page, ti) OUT_PREFIX"""
import sys, csv, subprocess, tempfile, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

run, vol, tgt, pre = sys.argv[1:5]
src = open(os.path.dirname(os.path.abspath(__file__)) + '/ocr_lines.py').read()
ns = {}
exec('import numpy as np\ndef lines_of' + src.split('def lines_of')[1].split('def ocr_page')[0], ns)
lines_of = ns['lines_of']
tok = json.load(open(f'{run}/tokens.json', encoding='utf-8'))
rows = [l.rstrip('\n').split('\t') for l in open(tgt, encoding='utf-8') if l[0].isdigit()]
pdf = f'/home/user/src/kmscan/b{vol}.pdf'
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 17)
W, PER = 1460, 8
cache = {}
cells = []
with tempfile.TemporaryDirectory() as d:
    for p, ti in rows:
        t = tok[p]
        ti = int(ti)
        ln = t[ti][4]
        if int(p) not in cache:
            cache.clear()
            subprocess.run(['pdftoppm', '-f', p, '-l', p, '-r', '300', '-gray', pdf, d + '/p'], check=True)
            f = d + '/' + [x for x in os.listdir(d) if x.endswith('.pgm')][0]
            img = Image.open(f).copy(); os.remove(f)
            cache[int(p)] = (img, lines_of(img))
        img, ls = cache[int(p)]
        if not ls:
            continue
        a, b = min(max(0, ln - 1), len(ls) - 1), min(len(ls) - 1, ln + 1)
        c = img.crop((0, max(0, ls[a][0] - 6), img.width, min(img.height, ls[b][1] + 6)))
        c = c.resize((W, int(c.height * W / c.width)))
        same = [x[0] if i != ti else f'[[{x[0]}]]' for i, x in enumerate(t) if x[4] == ln]
        cells.append((p, ti, t[ti][0], ' '.join(same), c))
idx = open(f'{pre}.tsv', 'w', encoding='utf-8')
idx.write('id\tpage\tti\tword\n')
for sh in range(0, len(cells), PER):
    part = cells[sh:sh + PER]
    H = sum(c.height + 30 for *_, c in part)
    S = Image.new('L', (W, H), 255)
    dr = ImageDraw.Draw(S)
    y = 0
    for k, (p, ti, w, line, c) in enumerate(part):
        n = sh + k
        S.paste(c, (0, y))
        y += c.height
        dr.text((0, y + 4), f'#{n} p{p}: {line}'[:150], fill=0, font=font)
        y += 30
        idx.write(f'{n}\t{p}\t{ti}\t{w}\n')
    S.save(f'{pre}_{sh // PER:02d}.png')
print(len(cells), 'cells', (len(cells) + PER - 1) // PER, 'sheets')
