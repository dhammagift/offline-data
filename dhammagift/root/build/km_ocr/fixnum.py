"""fixnum.py IN_PAGES OUT_PAGES LOG: the paragraph numbers the OCR glued to a word or split ("hoti714]", "[4" "3]")
become "word [n]", by the run of the numbers (each paragraph is the one before + 1); a footnote mark glued to a
word ("ratti1", "sāssa(1") becomes "(n)". Every change is logged; what fits neither stays as it is and is listed.
usage: fixnum.py IN_PAGES OUT_PAGES LOG [BY_EYE_TSV: page, the word as the OCR has it, as the scan has it]"""
import json, re, sys
P = json.load(open(sys.argv[1], encoding='utf-8'))
log = open(sys.argv[3], 'w', encoding='utf-8')
dig = lambda w: re.sub(r'\D', '', w)
let = lambda w: re.sub(r'[\d\[\]\(\)]', '', w)
E = 1
left = []
MAN = {}
for l in open(sys.argv[4] if len(sys.argv) > 4 else 'fixnum_man.tsv', encoding='utf-8'):  # read on the scan by eye
    a, b, c = l.rstrip('\n').split('\t'); MAN[(int(a), b)] = c
for pg in P:
    v, p, s = pg
    if p > 716: continue
    head, body = s.split('\n', 2)[:2], s.split('\n', 2)[2]
    lines = [l.split(' ') for l in body.split('\n')]
    for i, l in enumerate(lines):
        for j, w in enumerate(l):
            if (p, w) in MAN:
                new = MAN.pop((p, w)); log.write(f'{p}\t{w}\t{new}\tby eye\n'); l[j] = new
    lines = [' '.join(l).split(' ') for l in lines]
    flat = [(i, j) for i, l in enumerate(lines) for j, w in enumerate(l) if w]
    k = 0
    while k < len(flat):
        i, j = flat[k]; w = lines[i][j]
        m = re.fullmatch(r'\[(\d+)\]', w)
        if m:
            n = int(m.group(1))
            if E - 2 <= n <= E + 10: E = n + 1
            elif str(E) in m.group(1) or (m.group(1) in str(E) and len(str(E)) - len(m.group(1)) == 1):
                log.write(f'{p}\t{w}\t[{E}]\n'); lines[i][j] = f'[{E}]'; E += 1
            else: left.append((p, w, E))
            k += 1; continue
        if not re.search(r'\d', w) or re.fullmatch(r'\D+\(\d\)\.?', w) or w == '(3)':
            k += 1; continue
        d, nxt = dig(w), None
        if k + 1 < len(flat):
            i2, j2 = flat[k + 1]; w2 = lines[i2][j2]
            if re.fullmatch(r'\W*\d+\W*', w2): nxt = (i2, j2, w2)
        e = str(E)
        if nxt and e in d + dig(nxt[2]) and e not in d:  # split over two tokens: "[4" "3]"
            new = (let(w) + ' ' if let(w).strip('.') else let(w)) + f'[{E}]'
            log.write(f'{p}\t{w} {nxt[2]}\t{new}\n'); lines[i][j] = new; lines[nxt[0]][nxt[1]] = ''
            E += 1; k += 2; continue
        if e in d or (d in e and len(e) - len(d) == 1 and len(e) > 1 and (len(d) > 1 or re.search(r'[\[\]\)]', w))):
            lw = let(w)
            new = f'[{E}] ' + lw if re.match(r'\W*\d', w) and lw.strip('.') else (lw + ' ' if lw.strip('.') else lw) + f'[{E}]'
            log.write(f'{p}\t{w}\t{new}\n'); lines[i][j] = new.strip()
            E += 1; k += 1; continue
        if let(w) and len(d) == 1 and re.fullmatch(r'[^\d]+\(?\d', w):  # a footnote mark: ratti1, sāssa(1
            new = re.sub(r'\(?(\d)$', r'(\1)', w)
            log.write(f'{p}\t{w}\t{new}\n'); lines[i][j] = new
            k += 1; continue
        left.append((p, w, E)); k += 1
    pg[2] = '\n'.join(head) + '\n' + '\n'.join(' '.join(x for x in l if x) for l in lines)
json.dump(P, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False)
print('left', len(left)); print(left); print('unused', MAN)
