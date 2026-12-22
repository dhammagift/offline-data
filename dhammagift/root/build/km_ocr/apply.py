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
        if new == '{fnline}':  # the whole line is a footnote's
            ln = t[4]
            for u in tok[r['page']]:
                if u[4] == ln and u[0]:
                    open(f'{run}/removed_read.tsv', 'a', encoding='utf-8').write(f"{r['page']}\t-\tfootnote\t{u[0]}\n")
                    u[0] = ''
                    n['footnote'] += 1
            continue
        if new.startswith('{') and new.endswith('}'):  # {fn} a footnote's word, {dup} a hyphen fragment the next word repeats, {head} a running head, {noise} a speck off the text block read as letters, {join} the rest of a word the line before begins (its letters are in that word now)
            why = {'{fn}': 'footnote', '{dup}': 'fragment', '{head}': 'head', '{noise}': 'margin speck', '{join}': 'joined to the word before'}[new]
            open(f'{run}/removed_read.tsv', 'a', encoding='utf-8').write(f"{r['page']}\t{r['ti']}\t{why}\t{t[0]}\n")
            t[0] = ''
            n[why] += 1
            continue
        if new in ('', '?', '='):
            continue
        if new.startswith('<<'):  # the rest of a word hyphenated at the line before: joined to that line's last token
            q, qi = r['page'], int(r['ti']) - 1
            if qi < 0:
                q = PG[PG.index(q) - 1]; qi = len(tok[q]) - 1
            while not tok[q][qi][0]:
                qi -= 1
            tok[q][qi][0] = new[2:]
            t[0] = ''
            n['joined_back'] += 1
            continue
        if new.endswith(' +1'):  # the word goes on after the line's hyphen: the next token is its rest
            new = new[:-3]
            nx = next_tok(r['page'], int(r['ti']))
            if not nx[0]:  # its rest already set apart (a fragment the first reading removed)
                n["joined_done"] += 1
            nx[0] = ''
            n['joined'] += 1
        if new != t[0]:
            t[0] = new
            n[col] += 1
put(f'{run}/fixed.tsv', 'new')
put(f'{run}/readings.tsv', 'reading')
put(f'{run}/readings2.tsv', 'reading')  # the second reading, of what the first left "?" or disputed again
put(f'{run}/readings3.tsv', 'reading')  # the third: the words the editions' lexicon does not know, read on the scan
put(f'{run}/readings4.tsv', 'reading')  # a word the print hyphenates at a line end, left in two: joined where the other editions have it as one in that segment (splits.py)
import itertools, os as _os
for r in itertools.chain(*(csv.DictReader(open(f, encoding='utf-8'), delimiter='\t') for f in (f'{run}/readings.tsv', f'{run}/readings2.tsv', f'{run}/readings3.tsv', f'{run}/readings4.tsv') if _os.path.exists(f))):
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
if len(sys.argv) > 3:  # the tokens as they stand after the decisions, for a further check
    json.dump(tok, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False)
