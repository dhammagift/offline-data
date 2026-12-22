"""append second-pass readings (sheet index id/page/ti/word + id<TAB>reading) to RUN/readings.tsv; checks like merge.py"""
import sys, csv, json, re
run, idx, rd = sys.argv[1:4]
tok = json.load(open(f'{run}/tokens.json', encoding='utf-8'))
PG = sorted(tok, key=int)
def next_tok(p, ti):
    return tok[p][ti + 1] if ti + 1 < len(tok[p]) else tok[PG[PG.index(p) + 1]][0]
key = lambda w: re.sub(r'(.)\1', r'\1', re.sub(r'[^a-zāīūṃṅñṭḍṇḷ]', '', w.lower()).replace('ṃ', 'm'))
I = {r['id']: r for r in csv.DictReader(open(idx, encoding='utf-8'), delimiter='\t')}
rows = []
for l in open(rd, encoding='utf-8'):
    i, r = l.rstrip('\n').split('\t')
    x = I[i]
    rows.append(f"{x['page']}\t{x['ti']}\t{x['word']}\t{r}\n")
    if r.endswith(' +1'):
        nx = next_tok(x['page'], int(x['ti']))[0]
        if not key(r[:-3]).endswith(key(nx)[-3:]):
            print('CHECK', i, x['word'], '->', r, '| next:', nx)
    elif r.startswith('<<'):
        pv = tok[x['page']][int(x['ti']) - 1][0] if int(x['ti']) else '(prev page)'
        print('BACK', i, x['word'], '->', r, '| prev:', pv)
    elif r not in ('=', '?', '^') and not r.startswith('{') and key(x['word'])[:2] != key(r)[:2]:
        pv = tok[x['page']][int(x['ti']) - 1][0] if int(x['ti']) else ''
        print('START', i, x['word'], '->', r, '| prev:', pv)
open(f'{run}/readings2.tsv', 'w', encoding='utf-8').write('page\tti\tword\treading\n' + ''.join(rows))
