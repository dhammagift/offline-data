"""punct.py IN_PAGES OUT_PAGES LOG: the OCR's reading of the Khmer full stop "។" as "]", "[", ".." or "…" made a full
stop again; a stop glued to the next word set apart; "()" with nothing in it dropped. Paragraph numbers [n] and
footnote marks (n) stay. Words are not touched: every change is logged."""
import json, re, sys
P = json.load(open(sys.argv[1], encoding='utf-8')); log = open(sys.argv[3], 'w', encoding='utf-8')
def fix(w):
    if re.fullmatch(r'\[\d+\]|\(\d\)', w): return w
    if re.search(r'\[\d+\]', w):  # a paragraph number glued to a stop: ".[87]"
        return ' '.join(x for x in (fix(p) for p in re.split(r'(\[\d+\])', w) if p) if x)
    m = re.fullmatch(r'(.*?)(\(\d\))', w)  # a word with its footnote mark
    if m and m.group(1): return fix(m.group(1)) + m.group(2)
    x = w.replace('[', '').replace(']', '').replace('…', '.')
    x = re.sub(r'\.{2,}', '.', x)
    x = re.sub(r'^\.(?=[^\W\d_])', '. ', x)
    return '' if x in ('()', '') else x
n = 0
for pg in P:
    if pg[1] > 716: continue
    head, body = pg[2].split('\n', 2)[:2], pg[2].split('\n', 2)[2]
    lines = []
    for l in body.split('\n'):
        out = []
        for w in l.split(' '):
            x = fix(w) if w else w
            if x != w: log.write(f'{pg[1]}\t{w}\t{x}\n'); n += 1
            if x: out.append(x)
        lines.append(' '.join(out))
    # a stop after a word that ends with one (the OCR read "។" twice)
    flat = '\n'.join(lines)
    flat2 = re.sub(r'(?<=\.)((?:\s)+)\.(?=\s|$)', lambda m: m.group(1).replace(' ', '') if '\n' in m.group(1) else '', flat)
    if flat2 != flat: log.write(f'{pg[1]}\tdouble stops\t{flat.count(".") - flat2.count(".")}\n'); n += 1
    lines = flat2.split('\n')
    pg[2] = '\n'.join(head) + '\n' + '\n'.join(lines)
json.dump(P, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False)
print(n, 'changed')
