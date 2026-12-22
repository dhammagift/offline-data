"""readings.tsv from a sheet index and my readings (id, reading); prints the +1 joins whose next token does not end the word"""
import sys, csv, json, re
run, idx, rd = sys.argv[1:4]
tok = json.load(open(f'{run}/tokens.json', encoding='utf-8'))

PG = sorted(tok, key=int)
def next_tok(p, ti):
    """the token after (p, ti): on the same page, else the first on the next page (a word hyphenated across pages)"""
    if ti + 1 < len(tok[p]):
        return tok[p][ti + 1]
    q = PG[PG.index(p) + 1]
    return tok[q][0]
key = lambda w: re.sub(r'(.)\1', r'\1', re.sub(r'[^a-zāīūṃṅñṭḍṇḷ]', '', w.lower()).replace('ṃ', 'm'))
I = {r['id']: r for r in csv.DictReader(open(idx, encoding='utf-8'), delimiter='\t')}
out = open(f'{run}/readings.tsv', 'w', encoding='utf-8')
out.write('page\tti\tword\treading\n')
for l in open(rd, encoding='utf-8'):
    i, r = l.rstrip('\n').split('\t')
    x = I[i]
    out.write(f"{x['page']}\t{x['ti']}\t{x['word']}\t{r}\n")
    if r not in ('=', '?', '^') and not r.startswith('{') and not r.endswith(' +1') and key(x['word'])[:2] != key(r)[:2]:
        print('START', i, x['word'], '->', r, '| prev token:', tok[x['page']][int(x['ti']) - 1][0] if int(x['ti']) else '')
    if r.endswith(' +1'):
        nx = next_tok(x['page'], int(x['ti']))[0]
        if int(x['ti']) + 1 >= len(tok[x['page']]):
            print('PAGE', i, x['word'], '->', r, '| next page first token:', nx)
        pv = tok[x['page']][int(x['ti']) - 1][0] if int(x['ti']) else ''
        if key(x['word'])[:2] != key(r)[:2]:
            print('START', i, x['word'], '->', r, '| prev token:', pv)
        if not key(r[:-3]).endswith(key(nx)[-3:]):
            print('CHECK', i, x['word'], '->', r, '| next token:', nx)
