"""Khmer OCR, step 3: put the decisions into the tokens and write the pages again (for build.py).
fixed.tsv: another OCR run's word that an edition has; readings.tsv: the word read on the scan by eye
(page, ti, ocr word, reading; "?" = not legible, the OCR word stays). Every token keeps its place: no word dropped.
usage: apply.py RUN_DIR OUT_PAGES_JSON"""
import sys, json, csv, collections
run, out = sys.argv[1:3]
tok = json.load(open(f'{run}/tokens.json', encoding='utf-8'))

PG = sorted(tok, key=int)
def next_tok(p, ti):
    """the token after (p, ti): on the same page, else the first on the next page (a word hyphenated across pages)"""
    if ti + 1 < len(tok[p]):
        return tok[p][ti + 1]
    q = PG[PG.index(p) + 1]
    return tok[q][0]
n = collections.Counter()
def put(path, col):
    try:
        rows = list(csv.DictReader(open(path, encoding='utf-8'), delimiter='\t'))
    except FileNotFoundError:
        return
    for r in rows:
        t = tok[r['page']][int(r['ti'])]
        new = r[col].strip()
        if new == '^':  # taken into the word before it (hyphenated across a line): checked below
            continue
        assert t[0] == r['word'] or col == 'reading' and t[0] == r.get('was', t[0]), (r, t)
        if new.startswith('{') and new.endswith('}'):  # {fn} a footnote's word, {dup} a hyphen fragment the next word repeats, {head} a running head
            why = {'{fn}': 'footnote', '{dup}': 'fragment', '{head}': 'head'}[new]
            open(f'{run}/removed_read.tsv', 'a', encoding='utf-8').write(f"{r['page']}\t{r['ti']}\t{why}\t{t[0]}\n")
            t[0] = ''
            n[why] += 1
            continue
        if new in ('', '?', '='):
            continue
        if new.endswith(' +1'):  # the word goes on after the line's hyphen: the next token is its rest
            new = new[:-3]
            nx = next_tok(r['page'], int(r['ti']))
            assert nx[0], (r, nx)
            nx[0] = ''
            n['joined'] += 1
        if new != t[0]:
            t[0] = new
            n[col] += 1
put(f'{run}/fixed.tsv', 'new')
put(f'{run}/readings.tsv', 'reading')
for r in csv.DictReader(open(f'{run}/readings.tsv', encoding='utf-8'), delimiter='\t'):
    if r['reading'].strip() == '^':
        assert tok[r['page']][int(r['ti'])][0] == '', r  # emptied by the word before it
vol = json.load(open(f'{run}/pages.json', encoding='utf-8'))[0][0]
HEADS, HEADALL = {}, {}
for l in open(f'{run}/removed.tsv', encoding='utf-8'):
    c = l.rstrip('\n').split('\t')
    if len(c) == 4 and c[2] == 'head':
        HEADALL.setdefault(c[0], []).append(c[3])
pages = []
for p in sorted(tok, key=int):
    lines = collections.OrderedDict()
    for t in tok[p]:
        if t[0]:
            lines.setdefault(t[4], []).append(t[0])
    body = '\n'.join(' '.join(l) for l in lines.values())
    if body.strip():
        # build_editions.km_stream drops a page's first two lines as page number and running head (as the typed
        # volumes have them); vote2 took them off already, so they are put back for it to drop
        # the volume's first page opens the book: its top lines are the title, kept (km_stream makes it a heading)
        top = ' '.join(HEADALL.get(p, [])) if not pages else 'x'
        pages.append([vol, int(p), f'{p}\n{top or "x"}\n' + body])  # x: a running head for km_stream to drop (a real one with an ordinal reads to it as a title)
json.dump(pages, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
print(dict(n))
