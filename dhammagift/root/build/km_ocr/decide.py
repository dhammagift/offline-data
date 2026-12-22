"""Khmer OCR, step 2: check each placed word against the editions' words of its own segment (ms, mso, my, bjt, th,
pts; the segments next to it too). A word one of them has (spelling aside: ṃ/m, doubled letters, word spacing) is
kept as the OCR has it. If not, and another OCR run has a word one of them has, that word is taken (the scan is read
so by an OCR run, and an edition prints it so). Otherwise the word is disputed: an OCR error or a reading of the
Khmer edition alone, to be read on the scan. No word is dropped.
usage: decide.py RUN_DIR COLL BOOK"""
import sys, json, glob, re, difflib, os, collections
run, coll, book = sys.argv[1:4]
ED = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../pli')
MS = '/home/user/src/bilara-data/root/pli/ms/sutta'
key = lambda w: re.sub(r'[^a-zāīūṃṅñṭḍṇḷ]', '', w.lower().replace('ṁ', 'ṃ'))
loose = lambda w: re.sub(r'(.)\1', r'\1', key(w).replace('ṃ', 'm'))

files = sorted(glob.glob(f'{run}/out/root/pli/km/sutta/{coll}/{book}/*_root-pli-km.json'),
               key=lambda f: [int(x) for x in re.findall(r'\d+', os.path.basename(f).split('_')[0])])
S = []  # [file, key, i, word]
data = {}
for f in files:
    d = json.load(open(f, encoding='utf-8'))
    data[f] = d
    for k, t in d.items():
        for i, w in enumerate(t.split()):
            S.append([f, k, i, w])
seg_order = [(f, k) for f in files for k in data[f]]
pos = {x: n for n, x in enumerate(seg_order)}


def ed_words(f, k):
    name = os.path.basename(f).split('_')[0]
    sub = os.path.relpath(os.path.dirname(f), f'{run}/out/root/pli/km/sutta')
    out = set()
    for ed in ('mso', 'my', 'bjt', 'th', 'pts'):
        p = f'{ED}/{ed}/sutta/{sub}/{name}_root-pli-{ed}.json'
        if os.path.exists(p):
            out |= {loose(w) for w in json.load(open(p, encoding='utf-8')).get(k, '').split()}
    p = f'{MS}/{sub}/{name}_root-pli-ms.json'
    if os.path.exists(p):
        out |= {loose(w) for w in json.load(open(p, encoding='utf-8')).get(k, '').split()}
    return out


cache = {}
W = int(os.environ.get("WIN", "1"))
def E(n):  # words of segment n and its neighbours
    if n not in cache:
        cache[n] = set().union(*(ed_words(*seg_order[m]) for m in range(max(0, n - W), min(len(seg_order), n + W + 1))))
    return cache[n]


tok = json.load(open(f'{run}/tokens.json', encoding='utf-8'))
V = [(int(p), ti, r) for p in sorted(tok, key=int) for ti, r in enumerate(tok[p])]
read = set()
if os.path.exists(f'{run}/readings.tsv'):
    read = {(int(l.split('\t')[0]), int(l.split('\t')[1])) for l in open(f'{run}/readings.tsv', encoding='utf-8') if l[0].isdigit()}
sm = difflib.SequenceMatcher(None, [key(w) for *_, w in S], [key(r[0]) for _, _, r in V], autojunk=False)
src = {}
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op == 'equal' or (op == 'replace' and i2 - i1 == j2 - j1):
        for k in range(i2 - i1):
            src[i1 + k] = V[j1 + k]
stat = collections.Counter()
disp = open(f'{run}/disputed.tsv', 'w', encoding='utf-8')
disp.write('file\tkey\tword\tcc0\tb5\tkp\tpage\tline\tti\tms\n')
fixes = open(f'{run}/fixed.tsv', 'w', encoding='utf-8')
fixes.write('page\tti\tword\tnew\n')
for n, (f, k, i, w) in enumerate(S):
    e = E(pos[(f, k)])
    nxt = S[n + 1][3] if n + 1 < len(S) else ''
    prv = S[n - 1][3] if n else ''
    if not loose(w) or loose(w) in e or loose(w + nxt) in e or loose(prv + w) in e:
        stat['ok'] += 1
        continue
    p, ti, r = src.get(n, (None, None, [w, None, None, None, None]))
    if (p, ti) in read:
        stat['read'] += 1
        continue
    alts = [x for x in r[1:4] if x and loose(x) in e]
    if alts and p is not None:
        stat['fixed'] += 1
        fixes.write(f'{p}\t{ti}\t{r[0]}\t{alts[0]}\n')
        continue
    stat['disputed'] += 1
    msd = json.load(open(glob.glob(f'{MS}/**/{os.path.basename(f).split("_")[0]}_root-pli-ms.json', recursive=True)[0]))
    disp.write(f'{os.path.basename(f).split("_")[0]}\t{k}\t{w}\t{r[1] or ""}\t{r[2] or ""}\t{r[3] or ""}\t{p}\t{r[4]}\t{ti}\t{msd.get(k, "")}\n')
tot = sum(stat.values())
print(dict(stat), 'disputed %.2f%%' % (100 * stat['disputed'] / tot))
