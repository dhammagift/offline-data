"""Khmer OCR, step 1: merge three OCR runs of a volume (cc0, b5, khm-pali; the same line crops) word by word.
cc0's word stays unless it is not in the lexicon of the printed editions (mso, my, bjt, th, pts) and another run's
word at that place is. A word split by a line break (Khmer prints no hyphen; the OCR often reads ")" there) is joined.
The page-number line and the running head are dropped and the footnotes (o. ma. ...) set apart: all of them are
written to removed.tsv, so no line is lost unseen.
Out: pages json [vol, page, text] for build.py, tokens json {page: [[word, cc0, b5, kp, line], ...]} for decide.py.
usage: vote2.py VOL EDITIONS_ROOT COLL OUT_DIR"""
import sys, json, glob, re, difflib, collections, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from km_translit import km2ro

vol, root, coll, out = sys.argv[1:5]
os.makedirs(out, exist_ok=True)
OCR = '/home/user/src/kmocr'
FOOT = re.compile(r'^\W{0,2}(o{1,2}|\d{1,2})\s*\.\s*(ma|sī|syā|pa|ka|ṭī|po|ṭi|aṭṭha)\s*\.')
HEAD = re.compile(r'(piṭake|nikāyassa|saṃyuttassa|vaggassa|paṇṇāsake)')


def kmline(s):  # as build_editions.km_line
    s = s.replace('\u17d4', '.').replace('\u0e2f', '.')
    s = re.sub(r'a?\u17b9', 'iṃ', s).replace('\u17ba', 'īṃ')
    s = re.sub(r'[\u1780-\u17ff]', '', s)
    return s.replace('bv', 'bb')


def key(w):
    return re.sub(r'[^a-zāīūṃṅñṭḍṇḷ]', '', w.lower().replace('ṁ', 'ṃ'))


lex = collections.Counter()
for ed in ('mso', 'my', 'bjt', 'th', 'pts'):
    for f in glob.glob(f'{root}/{ed}/sutta/{coll}/**/*.json', recursive=True):
        for t in json.load(open(f, encoding='utf-8')).values():
            for w in t.split():
                if key(w):
                    lex[key(w)] += 1
inlex = lambda w: (not key(w)) or key(w) in lex


def pages(suf):
    d = {}
    for f in glob.glob(f'{OCR}/lines-{vol}{suf}-w*.jsonl'):
        for l in open(f, encoding='utf-8'):
            r = json.loads(l)
            ls = [re.sub(r'(?<=\w)\)(?=\w)', '', kmline(km2ro(x))) for x in r['text'].split('\n')]
            d[r['pdf_page']] = ls
    return d


def toks(lines):
    return [(t, i) for i, l in enumerate(lines) for t in l.split() + ['\n']]


A, B, C = pages(''), pages('.b5'), pages('.kp')
if os.environ.get('NOVOTE'):
    B = C = A
stat = collections.Counter()
outp, outt = [], {}
removed = open(f'{out}/removed.tsv', 'w', encoding='utf-8')
removed.write('page\tline\twhy\ttext\n')
for p in sorted(A):
    at = toks(A[p])
    a = [t for t, _ in at]
    alts = []
    for X in (B, C):
        x = [t for t, _ in toks(X.get(p, []))]
        m = {}
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, x, autojunk=False).get_opcodes():
            if op == 'replace' and i2 - i1 == j2 - j1:
                for k in range(i2 - i1):
                    m[i1 + k] = x[j1 + k]
            elif op == 'replace':
                m[(i1, i2)] = x[j1:j2]
        alts.append(m)
    res = []  # [word, cc0, b5, kp, line]
    i = 0
    while i < len(a):
        w, ln = at[i]
        span = next((k for m in alts for k in m if isinstance(k, tuple) and k[0] == i), None)
        if span and '\n' not in a[span[0]:span[1]] and not all(inlex(t) for t in a[span[0]:span[1]]):
            cand = next((m.get(span) for m in alts if m.get(span) and '\n' not in m.get(span)
                         and all(inlex(t) for t in m.get(span))), None)
            if cand:
                res += [[c, None, None, None, ln] for c in cand]
                stat['span'] += 1
                i = span[1]
                continue
        if w == '\n':
            res.append(['\n', None, None, None, ln])
        else:
            c = [m.get(i, w) for m in alts]
            c = [x if x != '\n' else w for x in c]
            pick = w
            if not inlex(w):
                good = [x for x in c if inlex(x)]
                if good:
                    pick = good[0]
                    stat['word'] += 1
            res.append([pick, w, c[0], c[1], ln])
        i += 1
    lines = [[]]
    for r in res:
        if r[0] == '\n':
            lines.append([])
        else:
            lines[-1].append(r)
    lines = [l for l in lines if l]
    # a word split by a line break: the edition prints a hyphen, which the OCR reads as ")", "ḥ", "." or drops,
    # sometimes with the fragment before it ("a-" of a-nattā); every run's line end is tried
    clean = lambda t: re.sub(r'[)\-.ḥ]+$', '', t)
    for k in range(len(lines) - 1):
        if not lines[k] or not lines[k + 1]:
            continue
        x, y = lines[k][-1], lines[k + 1][0]
        ln = x[4]
        ends = []
        for X in (A, B, C):
            ws = X.get(p, [])[ln].split() if ln < len(X.get(p, [])) else []
            if ws:
                ends.append(clean(ws[-1]))
        xw = clean(x[0])
        if not xw and len(lines[k]) > 1:  # a lone hyphen mark: the word before it is the line's last
            lines[k].pop()
            x = lines[k][-1]
            xw = clean(x[0])
            hy = True
        else:
            hy = x[0].endswith(')')
        frag = next((e for e in ends if e and key(e) != key(xw) and len(key(e)) <= 4 and key(e + y[0]) in lex), None)
        if frag and hy:
            lines[k + 1][0] = [frag + y[0], None, None, None, lines[k + 1][0][4]]
            stat['frag'] += 1
            continue
        if hy and xw != x[0]:
            x[0] = xw
            hy = True
        if (hy and key(xw + y[0]) in lex) or x[0].endswith(')') or ((not inlex(xw) or not inlex(y[0])) and key(xw + y[0]) in lex):
            lines[k][-1] = [xw + y[0], None, None, None, ln]
            lines[k + 1].pop(0)
            stat['join'] += 1
            continue
        # a fragment one run has after the word cc0 ends with (bhikkhave | a- / nattā)
        frag = next((e for e in ends if e and key(e) != key(xw) and len(key(e)) <= 4 and key(e + y[0]) in lex), None)
        if frag:
            lines[k + 1][0] = [frag + y[0], None, None, None, lines[k + 1][0][4]]
            stat['frag'] += 1
    lines = [l for l in lines if l]
    txt = lambda l: ' '.join(r[0] for r in l)
    # the page number and the running head on top
    for k in range(min(3, len(lines))):
        if HEAD.search(txt(lines[k])) and len(lines[k]) <= 8 and not txt(lines[k]).startswith('['):
            for j in range(k + 1):
                removed.write(f'{p}\t{lines[j][0][4]}\thead\t{txt(lines[j])}\n')
            lines = lines[k + 1:]
            break
    else:
        if lines and len(lines[0]) <= 2 and not re.search(r'sutt|vagg', txt(lines[0])):
            removed.write(f'{p}\t{lines[0][0][4]}\tpageno\t{txt(lines[0])}\n')
            lines = lines[1:]
    # footnotes at the foot
    while lines and FOOT.match(txt(lines[-1])):
        removed.write(f'{p}\t{lines[-1][0][4]}\tfootnote\t{txt(lines[-1])}\n')
        lines.pop()
    for l in lines:
        if l and re.match(r'^\[?\d+(-\d+)?\]', l[0][0]):
            l[0][0] = re.sub(r'^\[?(\d+(?:-\d+)?)\]', r'[\1]', l[0][0])
    allw = [r[0] for l in lines for r in l]
    if allw and sum(inlex(w) for w in allw) / len(allw) < 0.35:  # a page not in Pali (preface, contents, errata)
        for l in lines:
            removed.write(f'{p}\t{l[0][4]}\tnonpali\t{txt(l)}\n')
        lines = []
    outp.append([int(vol), p, '\n'.join(txt(l) for l in lines)])
    outt[p] = [r for l in lines for r in l]
    stat['words'] += sum(len(l) for l in lines)
json.dump(outp, open(f'{out}/pages.json', 'w', encoding='utf-8'), ensure_ascii=False)
json.dump(outt, open(f'{out}/tokens.json', 'w', encoding='utf-8'), ensure_ascii=False)
print(dict(stat), 'lexicon', len(lex))
