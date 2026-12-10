#!/usr/bin/env python3
"""Transliterate Khmer-script Pali pages from siliconwat/khmer-tipitaka-transcription to IAST.

Reads data/vol-NNN.jsonl (records {volume, page, leaf, text, edited}), keeps leaf == "pali",
and writes pali_pages.json: a list of [volume, page, text] as read by build_editions.py --km.

Left for build_editions.py km_line():
  - Khmer vowel signs ឹ / ឺ (U+17B9 / U+17BA) after a consonant ("tasmaឹ" -> "tasmiṃ")
  - "bv" (ព្វ) -> "bb"
  - stray Khmer combining/vowel signs (U+1780-U+17FF) and Thai ฯ (U+0E2F)

Validated against dhammagift/root/build/sources/km_pali_pages.json.gz:
  13,921 / 13,921 pages (100.00%) reproduced identically.

usage: km_translit.py DATA_DIR OUT_JSON [--validate REF_JSON_OR_GZ]
"""
import argparse, difflib, glob, gzip, json, os

KM_CONS = {
    'ក': 'k', 'ខ': 'kh', 'គ': 'g', 'ឃ': 'gh', 'ង': 'ṅ',
    'ច': 'c', 'ឆ': 'ch', 'ជ': 'j', 'ឈ': 'jh', 'ញ': 'ñ',
    'ដ': 'ṭ', 'ឋ': 'ṭh', 'ឌ': 'ḍ', 'ឍ': 'ḍh', 'ណ': 'ṇ',
    'ត': 't', 'ថ': 'th', 'ទ': 'd', 'ធ': 'dh', 'ន': 'n',
    'ប': 'p', 'ផ': 'ph', 'ព': 'b', 'ភ': 'bh', 'ម': 'm',
    'យ': 'y', 'រ': 'r', 'ល': 'l', 'វ': 'v', 'ស': 's', 'ហ': 'h', 'ឡ': 'ḷ',
    'អ': '',
}
KM_INDEP = {
    'ឥ': 'i', 'ឦ': 'ī', 'ឧ': 'u', 'ឩ': 'ū', 'ឫ': 'ṛ', 'ឬ': 'ṛ',
    'ឭ': 'ḷ', 'ឯ': 'e', 'ឰ': 'ai', 'ឱ': 'o', 'ឲ': 'o', 'ឳ': 'au',
}
KM_VOWEL = {
    'ា': 'ā', 'ិ': 'i', 'ី': 'ī', 'ុ': 'u', 'ូ': 'ū',
    'េ': 'e', 'ែ': 'e', 'ៃ': 'ai', 'ោ': 'o', 'ៅ': 'au',
    'ួ': 'ua', 'ើ': 'oe',
}
COENG = '\u17d2'
NIKAHIT = '\u17c6'
SKIP = {'\u200b', '\u17cb', '\u17cd', '\u17d0', '\u17cf', '\u17c9', '\u17ca'}


def km2ro(s):
    """Transliterate Khmer-script Pali text to IAST (matching km_pali_pages.json)."""
    out = []
    i, n = 0, len(s)
    while i < n:
        ch = s[i]
        if ch in SKIP:
            i += 1
            continue
        if ch in KM_CONS:
            out.append(KM_CONS[ch])
            j = i + 1
            while j < n and s[j] in SKIP:
                j += 1
            if j < n and s[j] == COENG:
                i = j + 1
                continue
            if j < n and s[j] in KM_VOWEL:
                out.append(KM_VOWEL[s[j]])
                i = j + 1
                continue
            out.append('a')
            i = j
            continue
        if ch in KM_INDEP:
            out.append(KM_INDEP[ch])
        elif ch == NIKAHIT:
            out.append('ṃ')
        elif ch == 'ះ':
            out.append('ḥ')
        elif ch in ('។', '៕'):
            out.append('.')
        elif '០' <= ch <= '៩':
            out.append(str(ord(ch) - ord('០')))
        else:
            out.append(ch)
        i += 1
    return ''.join(out)


def load_json(path):
    opener = gzip.open if path.endswith('.gz') else open
    with opener(path, 'rt', encoding='utf-8') as f:
        return json.load(f)


def build_pages(data_dir):
    pages = []
    for fp in sorted(glob.glob(os.path.join(data_dir, 'vol-*.jsonl'))):
        with open(fp, encoding='utf-8') as f:
            for line in f:
                r = json.loads(line)
                if r.get('leaf') == 'pali' and (r.get('text') or '').strip():
                    pages.append([r['volume'], r['page'], km2ro(r['text'])])
    pages.sort(key=lambda x: (x[0], x[1]))
    return pages


def main():
    ap = argparse.ArgumentParser(description='Transliterate Khmer Tipiṭaka Pali JSONL to pali_pages.json')
    ap.add_argument('data_dir', help='Directory containing vol-NNN.jsonl files')
    ap.add_argument('out_json', help='Output pali_pages.json path')
    ap.add_argument('--validate', help='Reference km_pali_pages.json[.gz] to validate against')
    a = ap.parse_args()

    pages = build_pages(a.data_dir)
    os.makedirs(os.path.dirname(os.path.abspath(a.out_json)), exist_ok=True)
    with open(a.out_json, 'w', encoding='utf-8') as f:
        json.dump(pages, f, ensure_ascii=False)
    vols = sorted({p[0] for p in pages})
    print(f'Wrote {len(pages)} pages across {len(vols)} volumes to {a.out_json}')

    if a.validate:
        ref = {(v, p): t for v, p, t in load_json(a.validate)}
        got = {(v, p): t for v, p, t in pages}
        common = sorted(set(ref) & set(got))
        same = 0
        diffs = []
        for k in common:
            if ref[k] == got[k]:
                same += 1
            else:
                sm = difflib.SequenceMatcher(None, ref[k], got[k])
                ops = [(t, ref[k][i1:i2], got[k][j1:j2]) for t, i1, i2, j1, j2 in sm.get_opcodes() if t != 'equal']
                diffs.append((k, ops[:3]))
        print(f'Validation against {a.validate}: {same}/{len(common)} ({same / len(common) * 100:.4f}%) exact')
        for k, ops in diffs[:20]:
            print(f'  DIFF {k}: {ops}')
        if diffs:
            raise SystemExit(1)


if __name__ == '__main__':
    main()
