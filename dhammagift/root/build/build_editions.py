#!/usr/bin/env python3
"""Build BJT and Myanmar (VRI CST) Pali root texts on SuttaCentral ms segment ids.

Sources (re-run after every pull, the BJT license requires keeping in sync):
  BJT  : github.com/pathnirvana/tipitaka.lk  public/static/text/*.json  (CC BY-ND, attribution tipitaka.lk)
  my   : github.com/VipassanaTech/tipitaka-xml  romn/*.mul.xml        (VRI Chaṭṭha Saṅgāyana)
  ms   : github.com/suttacentral/bilara-data   root/pli/ms/sutta     (ids and segmentation only)

The edition text is never edited: it is transliterated (BJT, Sinhala to Roman), split into
words and every word is assigned to one ms segment. Joining all segments gives back the whole
edition text in order. Edition headings go to the 0.x segments of the sutta they open,
footnotes / <note> readings to variant/, page and paragraph numbers to reference/.

usage: build_editions.py --bjt DIR --vri DIR --ms DIR --out DIR [--only sn1-10,sn45-49,an1,an2]
"""
import argparse
import html, bisect, collections, difflib, functools, glob, itertools, json, os, re, sys, unicodedata
import xml.etree.ElementTree as ET

# ---------------------------------------------------------------- Sinhala -> Roman

SI_VOWELS = {'අ': 'a', 'ආ': 'ā', 'ඇ': 'æ', 'ඈ': 'ǣ', 'ඉ': 'i', 'ඊ': 'ī', 'උ': 'u', 'ඌ': 'ū',
             'ඍ': 'ṛ', 'එ': 'e', 'ඒ': 'ē', 'ඓ': 'ai', 'ඔ': 'o', 'ඕ': 'ō', 'ඖ': 'au'}
SI_CONS = {'ක': 'k', 'ඛ': 'kh', 'ග': 'g', 'ඝ': 'gh', 'ඞ': 'ṅ', 'ඟ': 'ṅg', 'ච': 'c', 'ඡ': 'ch',
           'ජ': 'j', 'ඣ': 'jh', 'ඤ': 'ñ', 'ඥ': 'jñ', 'ඦ': 'ñj', 'ට': 'ṭ', 'ඨ': 'ṭh', 'ඩ': 'ḍ',
           'ඪ': 'ḍh', 'ණ': 'ṇ', 'ඬ': 'ṇḍ', 'ත': 't', 'ථ': 'th', 'ද': 'd', 'ධ': 'dh', 'න': 'n',
           'ඳ': 'nd', 'ප': 'p', 'ඵ': 'ph', 'බ': 'b', 'භ': 'bh', 'ම': 'm', 'ඹ': 'mb', 'ය': 'y',
           'ර': 'r', 'ල': 'l', 'ව': 'v', 'ශ': 'ś', 'ෂ': 'ṣ', 'ස': 's', 'හ': 'h', 'ළ': 'ḷ', 'ෆ': 'f'}
SI_SIGNS = {'ා': 'ā', 'ැ': 'æ', 'ෑ': 'ǣ', 'ි': 'i', 'ී': 'ī', 'ු': 'u', 'ූ': 'ū', 'ෘ': 'ṛ',
            'ෲ': 'ṝ', 'ෙ': 'e', 'ේ': 'ē', 'ෛ': 'ai', 'ො': 'o', 'ෝ': 'ō', 'ෞ': 'au'}
SI_VIRAMA, SI_ANUSVARA, ZWJ, ZWNJ = '්', 'ං', '‍', '‌'
SI_PRE = {'ෙ', 'ේ', 'ෛ', 'ො', 'ෝ', 'ෞ'}  # signs written left of the consonant


def si2ro(s):
    out, i, n = [], 0, len(s)
    while i < n:
        ch = s[i]
        if ch in SI_CONS:
            out.append(SI_CONS[ch])
            j = i + 1
            while j < n and s[j] in (ZWJ, ZWNJ):
                j += 1
            nx = s[j] if j < n else ''
            if nx == SI_VIRAMA:
                i = j + 1
                continue
            if nx in SI_SIGNS:
                out.append(SI_SIGNS[nx])
                i = j + 1
                continue
            out.append('a')
            i = j
            continue
        if ch in SI_SIGNS and i + 1 < n and s[i + 1] in SI_CONS and ch in SI_PRE:
            out.append(SI_CONS[s[i + 1]] + SI_SIGNS[ch])  # sign typed before its consonant (source typo)
            i += 2
            continue
        if ch in SI_SIGNS:
            out.append(SI_SIGNS[ch])  # a sign with no consonant: its vowel
        elif ch in SI_VOWELS:
            out.append(SI_VOWELS[ch])
        elif ch == SI_ANUSVARA:
            out.append('ṃ')
        elif ch in (ZWJ, ZWNJ, SI_VIRAMA):
            pass
        else:
            out.append(ch)
        i += 1
    return ''.join(out)


# ---------------------------------------------------------------- tokens

class Tok:
    __slots__ = ('text', 'norm', 'entry', 'refs', 'vars', 'heads', 'para', 'glue', 'end', 'block')

    def __init__(self, text, entry, glue=False):
        self.text, self.entry, self.glue = text, entry, glue
        self.norm = norm(text)
        self.refs, self.vars, self.heads, self.para = [], [], [], None
        self.end = False  # a word of a section end line ("upālipucchākathā niṭṭhitā"): no anchor
        self.block = False  # a word of a passage that stays whole in one segment (Stream.body(block=True))


def norm(w):
    w = unicodedata.normalize('NFD', w.lower())
    w = ''.join(c for c in w if not unicodedata.combining(c))
    w = w.replace('æ', 'a')
    w = re.sub(r'[^a-z0-9]', '', w)
    return '' if w.isdigit() else w  # a bare number (list mark, paragraph) is no word to align on


def tokenize(text, markers, entry):
    """text: entry string; markers: [(offset, kind, value)]. pb/para attach to the next word,
    note to the previous word. Returns list of Tok."""
    toks, spans = [], []
    for m in re.finditer(r'\S+', text):
        start = m.start()
        for k, part in enumerate(GLUED.split(m.group())):
            toks.append(Tok(part, entry, glue=k > 0))
            spans.append((start, start + len(part)))
            start += len(part)
    if not toks:
        return toks
    starts = [a for a, _ in spans]
    for off, kind, val in markers:
        if kind == 'note':
            k = max(0, bisect.bisect_left(starts, off) - 1)
            toks[k].vars.append((strip_punct(toks[k].text), val))
        else:
            k = bisect.bisect_left([b for _, b in spans], off + 1)
            k = min(k, len(toks) - 1)
            if kind == 'para':
                toks[k].para = toks[k].para or val
                toks[k].refs.append('para' + val)
            else:
                toks[k].refs.append(val)
    return toks


# words printed with no space between them: after , : ; ("tīhi:accayaṃ", "viditavedassa,purindadassa"), before an
# opening quote ("samāno‘na"), after an opening quote that follows -ṃ ("gotamaṃ’jinaṃ"). An elision mark stays inside
# the word ("cattāro’me" is ms "cattārome"), as does the enclitic ’ti / ’nti.
GLUED = re.compile(r"(?:(?<=[,:;])(?=[‘“’'\"]?[^\W\d_]))"
                   r"|(?:(?<=[^\W\d_]-)(?=[^\W\d_]))"  # BJT verse halves "rammā-agamā"
                   r"|(?:(?<=[^\W\d_][.?!])(?=[\[(]|[A-ZĀĪŪṬḌṆÑṄḶ]))"  # VRI "patthiyo.[iti", "ekanidānāni.Vihāravaggo"
                   r"|(?:(?<=[^\s(\[])(?=[\[(][^\W\d_]))"  # "attanā-(sabhiyāti", VRI "patthiyo’’.[iti"
                   r"|(?:(?<=[.?!])(?=[‘“]+[^\W\d_]))"  # VRI "nāgaseno’’ti?‘‘Na", "jānāhī’’ti.‘‘Suṭṭhu"
                   r"|(?:(?<=[–—])(?=[‘“’'\"]?[^\W\d_]))"  # BJT "gotama,–na"
                   # PTS dashes after a stop or between words: mn123:2.18 "āmantesi:-Tasmātiha", an4.1:1.3
                   # "āmantesi:--Bhikkhavo", an4.121:6.2 "paṭisañcikkhati--kāyaduccaritassa" (one hyphen inside a
                   # word stays: a compound); and a ? or ! with a word after it, mn84:5.44 "vā?kathaṃ"
                   r"|(?:(?<=[^\W\d_]--)(?=[‘“’'\"]?[^\W\d_]))|(?:(?<=[:;?!]-)(?=[‘“’'\"]?[^\W\d_]))"
                   r"|(?:(?<=[:;?!]--)(?=[‘“’'\"]?[^\W\d_]))"  # not the abbreviation mark "--pe--"
                   r"|(?:(?<=[^\W\d_][?!])(?=[‘“’'\"]?[^\W\d_])(?![‘“’'\"]?n?ti\b))"  # not BJT "vā?ti"
                   r"|(?:(?<=[^\W\d_])(?=-\d+$))"  # VRI Pātimokkha "Pubbakaraṇaṃ-4" (number of items)
                   r"|(?:(?<=[^\s…])(?=…(?:pe|la|pa)…))|(?:(?<=…(?:pe|la|pa)…)(?=[^\s…]))"  # VRI "nissajjitabbaṃ…pe…"
                   r"|(?:(?<=[^\W\d_])(?=[‘“][^\W\d_]))"
                   r"|(?:(?<=ṃ[’'])(?=[^\W\d_])(?!n?ti\b|ti[,.;:’'”]))")


def strip_punct(w):
    return re.sub(r'^[^\w]+|[^\w]+$', '', w)


# ---------------------------------------------------------------- heading classes

NUM_RE = re.compile(r'^[\s\d.\-–\[\]()]+$')


COLOPHON = re.compile(r'(samatt|nitthit)(o|a|am|ani|e)?$')


def colophon(text):
    """end lines of a section ("paṭhamo paṇṇāsako samatto", "akusalapeyyālaṃ niṭṭhitaṃ"): text, not a title"""
    w = [norm(x) for x in text.split() if norm(x)]
    if len(w) > 1 and ordinal(w[-1]):  # "... suttaṃ niṭṭhitaṃ navamaṃ"
        w = w[:-1]
    return bool(w) and bool(COLOPHON.match(w[-1]))


def head_class(text, big=False):
    t = norm(text)
    if 'namotassa' in t:
        return 'above'
    if NUM_RE.match(text):
        return 'num'
    if big or re.search(r'samyutt|nipat|pannasak|nikay|pitak|bhago', t):
        return 'above'
    if re.search(r'vagg|peyyal', t) and 'sutt' not in t:
        return 'vagga' if vagga_num(text) else 'above'
    return 'sutta'


class Stream:
    """Edition text as words; headings are kept aside and hang on the next body word."""

    def __init__(self):
        self.toks, self.pending, self.entry = [], [], 0

    def heading(self, text, cls, refs=()):
        text = re.sub(r'\s+', ' ', text).strip()
        if text:
            self.pending.append((cls, text))
        self.pending_refs = getattr(self, 'pending_refs', []) + list(refs)

    def body(self, text, markers, block=False):
        """block: a passage of the edition with no counterpart in ms line by line (the Thai Pātimokkha's own
        preliminaries): it goes whole into one segment, the first it reaches, not cut at the few words it shares"""
        self.entry += 1
        toks = tokenize(text, markers, self.entry)
        if not toks:
            return
        for t in toks:
            t.block = block
        if len(toks) <= 6 and colophon(text):
            for t in toks:
                t.end = True
        if self.pending:
            toks[0].heads, self.pending = self.pending, []
        if getattr(self, 'pending_refs', None):
            toks[0].refs[:0], self.pending_refs = self.pending_refs, []
        self.toks.extend(toks)


# ---------------------------------------------------------------- BJT reader

BJT_MARK = re.compile(r'\{([^}]*)\}')


def bjt_footnotes(page):
    fn = {}
    for f in page['pali'].get('footnotes', []):
        t = si2ro(f['text'])
        m = re.match(r'\s*([^\s.]+)\.\s*(.*)', t, re.S)
        if m:
            fn[m.group(1)] = bjt_variant(m.group(2))
    return fn


def bjt_variant(t):
    parts = []
    for p in t.split(';'):
        p = p.strip()
        m = re.match(r'(.*?)\s+[–-]\s+(.+)$', p)
        parts.append(f'{m.group(1)} ({m.group(2)})' if m else p)
    return '; '.join(x for x in parts if x)


def bjt_end_line(text, level, kind):
    """BJT prints the end line of a vagga / paṇṇāsaka like a title. A vagga that starts carries its number
    ("15. navapurāṇavaggo", "[5. parisavaggo]"), the end line has none ("navapurāṇavaggo pañcadasamo.",
    "catuttha gaṅgāpeyyāli"); a paṇṇāsaka end line ends with a full stop ("paṭhamo paṇṇāsako.")."""
    t = norm(text)
    if level >= 4 and kind == 'heading':  # book titles (sagāthavaggo)
        return False
    if re.search(r'vagg|peyyal', t) and not re.match(r'\s*\[?\d', text):
        return True
    return 'pannasak' in t and text.rstrip().endswith('.')


def bjt_entries(files):
    """yield (kind, text_roman, markers, level) in book order."""
    for f in files:
        d = json.load(open(f, encoding='utf-8'))
        name = os.path.basename(f)[:-5]
        for page in d['pages']:
            fn = bjt_footnotes(page)
            first = True
            for e in page['pali']['entries']:
                raw = si2ro(e['text']).replace('**', '').replace('__', '')
                raw = re.sub(r'-(pe|la)-', r'…\1…', raw).replace('...', '…')  # peyyāla marks as in ms
                if name.startswith('ap-kvu'):  # Kathāvatthu speaker marks: "sa. pu:", "pa. paṭiññā:", "anu. pā:"
                    raw = re.sub(r'\b(?:sa|pa|anu|paṭi)\.\s*(?:[a-zṭḍñṃāīū]{1,9}\.?\s*)?:\s*', '', raw)
                markers, buf, pos = [], [], 0
                for m in BJT_MARK.finditer(raw):
                    buf.append(raw[pos:m.start()])
                    off = sum(map(len, buf))
                    if m.group(1) in fn:
                        markers.append((off, 'note', fn[m.group(1)]))
                    pos = m.end()
                buf.append(raw[pos:])
                text = ''.join(buf)
                if first:
                    markers.insert(0, (0, 'pb', f'{name}.{page["pageNum"]}'))
                    first = False
                yield e['type'], text, markers, e.get('level') or 1


def tail_titles(entries):
    """Sutta titles printed after their text (BJT Jātaka: verse, then "4. macchajātakaṃ."; the vagga's text
    starts before its first title and its last title is followed by no text): end lines, text like ms
    "Macchajātakaṁ pañcamaṁ."."""
    def cls(i):
        kind, text, _, level = entries[i]
        if kind not in ('heading', 'centered') or colophon(text) or bjt_end_line(text, level, kind):
            return None
        if kind != 'heading':
            return 'centered'
        return head_class(text) if level == 1 else 'above'  # level 2+ is a vagga or higher (AN1 "14. etadaggapāḷi.")
    segs, i = [], 0
    while i < len(entries):
        j = i + 1
        while j < len(entries) and cls(j) not in ('vagga', 'above'):
            j += 1
        titles = [k for k in range(i + 1, j) if cls(k) == 'sutta']
        if titles:
            text_first = any(entries[k][0] in ('paragraph', 'gatha') for k in range(i + 1, titles[0]))
            nxt = entries[titles[-1] + 1] if titles[-1] + 1 < j else None
            text_after = nxt and nxt[0] in ('paragraph', 'gatha', 'unindented') and 'uddān' not in nxt[1]
            segs.append((titles, text_first, len(titles) > 1 and not text_after))
        i = j
    # a book where most vaggas print their titles after the text does so also in a vagga of one title (Thag 30-70)
    tail = sum(1 for _, first, clear in segs if first and clear)
    if not tail or tail * 2 < sum(1 for t, _, _ in segs if len(t) > 1):
        return set()
    return {k for titles, first, _ in segs if first for k in titles}


def bjt_stream(files, split_re=None):
    """Returns {chunk_number: Stream}; chunks split on saṃyutta headings when split_re given."""
    chunks, cur, n = {}, Stream(), 0
    pre = []
    entries = list(bjt_entries(files))
    tails = tail_titles(entries)
    for n_e, (kind, text, markers, level) in enumerate(entries):
        if kind in ('heading', 'centered'):
            m = split_re.match(text.strip()) if split_re and kind == 'heading' else None
            if m:
                n = int(m.group(1))
                cur = chunks.setdefault(n, Stream())
                for h in pre:
                    cur.heading(*h)
                pre = []
            cls = head_class(text, big=level >= 4 and kind == 'heading')
            if colophon(text) or bjt_end_line(text, level, kind) or n_e in tails:
                kind = 'body'
            elif kind == 'centered' and level == 1 and cls in ('sutta', 'vagga'):
                kind = 'body'  # end lines like "vaggo paṭhamo.", "saṃyuttaṃ samattaṃ."
            elif kind == 'centered' and cls in ('sutta', 'vagga'):
                cls = 'above'
            if kind != 'body':
                refs = [v for _, k, v in markers if k == 'pb']
                if split_re and not chunks:
                    pre.append((text, cls, refs))
                else:
                    cur.heading(text, cls, refs)
                continue
        mk = list(markers)
        m = re.match(r'\s*(\d+(?:\s*-\s*\d+)?)\.\s+', text)
        if m and kind in ('paragraph', 'unindented', 'gatha', 'body'):
            mk.append((0, 'para', m.group(1).replace(' ', '')))
            mk = [(max(0, o - m.end()), k, v) for o, k, v in mk]
            text = text[m.end():]
        if not chunks and split_re:
            chunks.setdefault(0, cur)
        cur.body(text, mk)
    if not split_re:
        chunks[0] = cur
    return chunks


# ---------------------------------------------------------------- VRI reader

def vri_root(path):
    raw = open(path, 'rb').read().decode('utf-16')
    raw = re.sub(r'<\?xml[^>]*\?>', '', raw)
    return ET.fromstring(raw)


def vri_flatten(el):
    """-> text, markers"""
    buf, markers = [], []

    def add(s):
        if s:
            buf.append(s)

    def walk(e, top=False):
        if not top:
            tag, rend = e.tag, e.get('rend')
            off = sum(map(len, buf))
            if tag == 'pb':
                markers.append((off, 'pb', e.get('ed') + e.get('n')))
            elif tag == 'note':
                markers.append((off, 'note', ''.join(e.itertext()).strip()))
            elif tag == 'hi' and rend == 'paranum':
                markers.append((off, 'para', ''.join(e.itertext()).strip()))
            elif tag == 'hi' and rend == 'dot':
                pass
            else:
                add(e.text)
                for c in e:
                    walk(c)
            add(e.tail)
            return
        add(e.text)
        for c in e:
            walk(c)

    walk(el, top=True)
    return ''.join(buf), markers


def vri_centre_title(text):
    """a centred line VRI prints as a title, not as text, that would otherwise be glued to the end of the segment
    before: the rule names of the Pātimokkha (`Kāyasaṃsaggasikkhāpadaṃ`, `Methunadhamma sikkhāpadaṃ`), printed
    before each rule; the subheadings of the Apadāna in brackets (`(Cintanākāro)`, `(1. Chattānisaṃso)`); a one-word
    section name (`Lakkhaṇakaṇḍaṃ` ja546, `Nayasaṅkhepo` ne3). Not an end line (it has a full stop), not an
    Abhidhamma remark in brackets (`(Ekamūlakaṃ.)`, `(Nissayampi ninnānaṃ)`)."""
    t = ' '.join(text.split())
    if not t or t[-1] in '.–,;:?!’' or len(t.split()) > 4:
        return False
    w = norm(t.split()[-1])
    return (w.endswith('sikkhapadam') or bool(re.fullmatch(r'\((\d+\.\s*)?[^\s().]+\)', t))
            or (len(t.split()) == 1 and bool(re.search(r'(kandam|sankhepo)$', w))))


def vri_stream(path, chunk_div=None):
    """path: a file or a list of files read as one text. chunk_div: 'samyutta' -> {n: Stream} by div id
    sn<k>_<n>; None -> {0: Stream}."""
    paths = path if isinstance(path, list) else [path]
    chunks = {}
    pre = Stream()
    stop = [None]

    class Stop(Exception):
        pass

    def walk(e, cur, types):
        for c in e:
            if c.tag == 'div':
                t = c.get('type')
                nxt = cur
                if chunk_div and t == chunk_div:
                    n = int(c.get('id').split('_')[-1])
                    nxt = chunks.setdefault(n, Stream())
                    if pre.pending and n == 1:
                        nxt.pending, pre.pending = pre.pending, []
                walk(c, nxt, types + [t])
                continue
            if c.tag not in ('p', 'head', 'trailer'):
                walk(c, cur, types)
                continue
            rend = c.get('rend') or ''
            text, markers = vri_flatten(c)
            if stop[0] and rend == 'chapter' and text.strip().startswith(stop[0]):
                raise Stop
            if (c.tag == 'head' or rend in ('title', 'subhead', 'nikaya', 'book', 'chapter')) and not colophon(text):
                big = rend in ('nikaya', 'book') or (c.tag == 'head' and types and types[-1] in ('book', 'samyutta'))
                cur.heading(text, head_class(text, big=big), [v for _, k, v in markers if k == 'pb'])
                continue
            if rend == 'hangnum':
                para = [v for _, k, v in markers if k == 'para']
                cur.heading((para[0] + '.') if para else text, 'num',
                            [v for _, k, v in markers if k == 'pb'] + ['para' + p for p in para])
                continue
            if rend == 'centre' and 'namotassa' in norm(text):
                cur.heading(text, 'above')
                continue
            if rend == 'centre' and vri_centre_title(text) or rend == 'bodytext' and len(text.split()) == 1 \
                    and norm(text).endswith('sikkhapadam'):  # 4 Pātimokkha rule names VRI marks up as text
                cur.heading(text, 'sutta', [v for _, k, v in markers if k == 'pb'])
                continue
            cur.body(text, markers)

    for path in paths:
        path, _, stop[0] = path.partition('|')  # 'vin04t.nrf.xml|Kaṅkhāvitaraṇī': the text before that chapter
        body = vri_root(path).find('.//body')
        if not chunk_div:
            chunks[0] = pre
        try:
            walk(body, pre, [])
        except Stop:
            pass
    return chunks


# ---------------------------------------------------------------- Mahāsaṅgīti as printed (World Tipiṭaka 2005)

def t2500_pages(vol_dir):
    """the pages of a volume of tipitaka2500.github.io in reading order: a page, then the pages under it"""
    def num(name):
        return [int(x) for x in re.findall(r'\d+', name)]

    def walk(d):
        # the order of the parent page's links: Paṭṭhāna pages are named by words (Hetu.html, Arammanadi.html)
        parent = open(d + '.html', encoding='utf-8').read() if os.path.exists(d + '.html') else ''
        name = os.path.basename(d)

        def order(f):  # 0.html, the opening page (Namo tassa), is not linked: it comes first
            at = parent.find(f'/{name}/{f}"')
            return (-1 if f == '0.html' else at if at >= 0 else len(parent), num(f))
        fs = [f for f in os.listdir(d) if f.endswith('.html')]
        fs += [f + '.html' for f in os.listdir(d) if os.path.isdir(os.path.join(d, f)) and f + '.html' not in fs]
        for f in sorted(fs, key=num if all(num(f) for f in fs) else order):
            if os.path.exists(os.path.join(d, f)):
                yield os.path.join(d, f)
            sub = os.path.join(d, f[:-5])
            if os.path.isdir(sub):
                yield from walk(sub)
    # the site's own "next" links give the reading order (the parent pages do not link every Paṭṭhāna page); where
    # the chain breaks (37P1 12.1.2: a link to a page kept elsewhere) or leaves the volume, go on with the first page
    # of the tree walk not read yet
    tree = [vol_dir + '.html'] + list(walk(vol_dir))
    done, pages = set(), []
    for cur in tree:
        while cur and cur not in done:
            done.add(cur)
            pages.append(cur)
            m = re.search(r'href="/tipitaka/([^"]+)" id="next"', open(cur, encoding='utf-8').read())
            cur = m and os.path.join(os.path.dirname(vol_dir), m.group(1))
            if not (cur and cur.startswith(vol_dir + '/') and os.path.exists(cur)):
                break
    # a page no link leads to (39P3 3.1.1 Naadhipati) goes back before the first page of a higher paragraph number
    paras = {p: [int(n) for n in re.findall(r'text-bg-light me-1" id="(\d+)"', open(p, encoding='utf-8').read())]
             for p in pages}
    top = 0
    for p in list(pages):
        if paras[p] and paras[p][0] < top:
            pages.remove(p)
            pages.insert(next(i for i, q in enumerate(pages) if paras[q] and paras[q][0] > paras[p][0]), p)
        top = max([top] + paras[p])
    yield from pages


# typos of the reconstruction, against the print and every other edition
T2500_FIXES = [('‘ānāmi passāmī’', '‘jānāmi passāmī’'),  # an1.439-446
               ('Pubbenivāsaṃ yoveti', 'Pubbenivāsaṃ yo vedi'),  # iti99:6.1
               ('kharapattasannitaṃ', 'kharapattasannibhaṃ')]  # ja526:41.2; misprints, compare/mso-typos.md


def t2500_stream(vol_dirs):
    """Mahāsaṅgīti Tipiṭaka Buddhavasse 2500 (Dhamma Society 2005), as reconstructed by tipitaka2500.github.io
    (CC0): the World Tipiṭaka text that SuttaCentral's ms was edited from, without SuttaCentral's edits. For comparison only."""
    st = Stream()
    for vol in vol_dirs:
        heads = []  # the last run of titles: the site repeats before a page, and before a paragraph inside it, the
        for path in t2500_pages(vol):  # titles of all the sections above (Kevaṭṭasutta Bhūtanirodhesakabhikkhuvatthu,
            t = open(path, encoding='utf-8').read()  # Hetugocchaka Hetuduka Pañhāvāra …); the print has each once
            t = t[t.find('<div class="container overflow-scroll">'):t.find('<div class="fixed_bottom')]
            t = re.sub(r'<nav.*?</nav>|<div class="m-4 p-4.*?</div>|<ul class="list-group.*?</ul>', '', t, flags=re.S)
            ms_ = list(re.finditer(r'<(h2|h3|p)([^>]*)>(.*?)</\1>', t, flags=re.S))  # h2: dn30, dn34, ds headings
            title = [' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', m.group(3))).split()) if m.group(1) == 'h3' else None
                     for m in ms_]
            skip = set()
            for i, m in enumerate(ms_):
                if title[i] is not None and (i == 0 or title[i - 1] is None):
                    run = list(itertools.takewhile(lambda x: x is not None, title[i:]))
                    n = 0
                    while n < min(len(run), len(heads)) and run[n] == heads[n]:
                        n += 1  # the titles still open
                    skip.update(range(i, i + n))
                    heads = run
            for i, m in enumerate(ms_):
                if i in skip:
                    continue
                tag, attr, inner = m.groups()
                para = re.search(r'text-bg-secondary[^>]*>\s*(\d+(?:-\d+)?)\.?\s*<', inner)
                inner = re.sub(r'<span class="badge[^>]*>.*?</span>', '', inner, flags=re.S)
                text = ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', inner)).split())
                text = re.sub(r'([»«]) ', r'\1', text)  # the Yamaka's question marks go with the question they open
                if not text:
                    continue
                for wrong, right in T2500_FIXES:
                    text = text.replace(wrong, right)
                if tag in ('h2', 'h3') or re.search(r'text-center h[13]', attr) and not colophon(text) or \
                        re.fullmatch(r'Namo tassa .*buddhassa\.?', text):
                    st.heading(text, head_class(text))
                else:
                    st.body(text, [(0, 'para', para.group(1))] if para else [])
    return st


# ---------------------------------------------------------------- PTS (GRETIL, Dhammakaya input)

PTS_TITLE = re.compile(r'(vagg(o|a|am|e|assa)|sutt(o|am|anta|antam)|nipat(o|a|am)|thero|theri|uddan(a|am)|'
                       r'bhanavar(a|o|am)|puccha|niddes(o|a))$')  # a title's last word; pucchāmi, vaggasārī, suttā are text
PTS_TITLE_EN = re.compile(r'^(chapter|book|division|similar)$')


def pts_stream(files):
    """Pali Text Society editions as input by the Dhammakaya Foundation (GRETIL 2_pali, plain text version, (C) PTS
    and Dhammakaya 2015, CC BY-SA 4.0). For comparison only, so its headings (a centred short line that is a title,
    in capitals or bold: `SN_1.1,1.1. Oghaṃ.`, English `CHAPTER I.`) are left out: they never fit the ms titles."""
    st = Stream()
    for f in files:
        t = open(f, encoding='utf-8', errors='replace').read()
        t = t[t.find('[page '):]
        if os.path.basename(f).startswith('jatak'):
            # the Jātaka is printed with its commentary: only the verses, set apart and numbered (`Ja_I,1.1(=1).1:`)
            # a verse run over a page break goes on in a span with no number (119 halves): read it too
            for m in re.finditer(r'<span class="blue">\s*(?:Ja_[^:]*:)?(.*?)</span>', t, flags=re.S):
                v = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'\|\|\s*Ja_[^|]*\|\|', ' ', m.group(1))))
                v = ' '.join(re.sub(r"';", "'", re.sub(r'[{}%]', ' ', v)).split())
                v = re.sub(r"(?<=[^\W\d_])['’]? (ti|'ti)(?=\W|$)", r'ti', v)  # `phalo ti` is ms `phalo”ti`
                if v:
                    st.body(v, [])
            continue
        # page headers and notes: <i>…</i>, <span class="red">…</span>; in MN I %…%, \[…]\
        t = re.sub(r'<span class="red">.*?</span>|<i>.*?</i>|%[^%\n]*%|\\\[.*?\]\\', ' ', t, flags=re.S)
        for line in re.split(r'<br>', t, flags=re.I):
            if re.search(r'\[page \d+', line):
                continue
            line = re.sub(r'<b>\s*\|\|[^<]*\|\|\s*</b>', ' ', line)  # verse numbers: || Th_12 ||
            bold = re.fullmatch(r'\s*<b>(.*)</b>\s*', line, flags=re.S)
            raw = re.sub(r'<[^>]+>', '', line).replace('\n', ' ')
            indent = len(raw) - len(raw.lstrip(' '))
            text = html.unescape(re.sub(r'<[^>]+>', ' ', bold.group(1) if bold else line)).replace("';", "'")
            text = re.sub(r'\b[A-Z][A-Za-z]*_[\w.,*]+\.?', ' ', text)  # Dhammakaya ids: SN_1.1,1.1.
            text = re.sub(r'(?<=[^\W\d_])\d+', '', text)  # footnote numbers on a word: paṭhamo.1
            text = ' '.join(re.sub(r'[{}%\x00-\x1f]', ' ', text).split())
            if not text or text.isdigit():
                continue
            letters = [c for c in text if c.isalpha()]
            caps = len(letters) > 1 and all(c.isupper() for c in letters)
            ws = [norm(w) for w in text.split() if norm(w)]
            title = indent >= 16 and len(ws) <= 6 and ('[' in text or any(PTS_TITLE.search(w) for w in ws[-1:])
                                                      or any(PTS_TITLE_EN.search(w) for w in ws[:1]))
            if not (bold or (caps and len(ws) <= 8) or title) or colophon(text):
                st.body(text, [])
    return st


# PTS volumes (file names in GRETIL 2_pali/1_tipit) and the SC books in them; the Jātaka is printed with its
# commentary (its verses are read); the Netti and Peṭakopadesa are not PTS input there
PTS = [('dn', 'dn1-13', '2_sut/1_digh/dighn1pu'), ('dn', 'dn14-23', '2_sut/1_digh/dighn2pu'),
       ('dn', 'dn24-34', '2_sut/1_digh/dighn3pu'), ('mn', 'mn1-76', '2_sut/2_majjh/majjn1pu'),
       ('mn', 'mn77-106', '2_sut/2_majjh/majjn2pu'), ('mn', 'mn107-152', '2_sut/2_majjh/majjn3pu'),
       ('sn', 'sn1-11', '2_sut/3_samyu/samyu1pu'), ('sn', 'sn12-21', '2_sut/3_samyu/samyu2pu'),
       ('sn', 'sn22-34', '2_sut/3_samyu/samyu3pu'), ('sn', 'sn35-44', '2_sut/3_samyu/samyu4pu'),
       ('sn', 'sn45-56', '2_sut/3_samyu/samyu5pu'), ('an', 'an1-3', '2_sut/4_angu/angut1pu'),
       ('an', 'an4', '2_sut/4_angu/angut2pu'), ('an', 'an5-6', '2_sut/4_angu/angut3pu'),
       ('an', 'an7-8', '2_sut/4_angu/angut4pu'), ('an', 'an9-11', '2_sut/4_angu/angut5pu'),
       ('kn', 'kp', '2_sut/5_khudd/khudp_pu'), ('kn', 'dhp', '2_sut/5_khudd/dhampdpu'),
       ('kn', 'ud', '2_sut/5_khudd/udana_pu'), ('kn', 'iti', '2_sut/5_khudd/itivutpu'),
       ('kn', 'snp', '2_sut/5_khudd/sutnippu'), ('kn', 'vv', '2_sut/5_khudd/vimvatpu'),
       ('kn', 'pv', '2_sut/5_khudd/petvatpu'), ('kn', 'thag', '2_sut/5_khudd/theragpu'),
       ('kn', 'thig', '2_sut/5_khudd/therigpu'), ('kn', 'tha-ap,thi-ap', '2_sut/5_khudd/apadanpu'),
       ('kn', 'ja', ','.join(f'2_sut/5_khudd/jatak{i}pu' for i in range(1, 7))),
       ('kn', 'bv', '2_sut/5_khudd/budvmspu'), ('kn', 'cp', '2_sut/5_khudd/carpitpu'),
       ('kn', 'mnd', '2_sut/5_khudd/nidde1pu'), ('kn', 'cnd', '2_sut/5_khudd/nidde2pu'),
       ('kn', 'ps', '2_sut/5_khudd/patis1pu,2_sut/5_khudd/patis2pu'), ('kn', 'mil', '../2_parcan/milindpu'),
       ('vinaya', 'pli-tv-bu-vb-pj,pli-tv-bu-vb-ss,pli-tv-bu-vb-ay,pli-tv-bu-vb-np', '1_vin/vin3s1pu'),
       ('vinaya', ','.join(f'pli-tv-{s}-vb-{k}' for s, ks in (('bu', ['pc', 'pd', 'sk', 'as']),
                                                              ('bi', ['pj', 'ss', 'np', 'pc', 'pd', 'sk', 'as']))
                           for k in ks), '1_vin/vin4s2pu'),
       ('vinaya', 'pli-tv-kd', '1_vin/vin1mapu,1_vin/vin2cupu'), ('vinaya', 'pli-tv-pvr', '1_vin/vin5papu'),
       ('abhidhamma', 'ds', '3_abh/dhamsgpu'), ('abhidhamma', 'vb', '3_abh/vibhanpu'), ('abhidhamma', 'dt', '3_abh/dhatukpu'),
       ('abhidhamma', 'pp', '3_abh/pugpan_pu'), ('abhidhamma', 'kv', '3_abh/kathavpu'),
       ('abhidhamma', 'ya', '3_abh/yamak_1pu,3_abh/yamak_2pu'),
       ('abhidhamma', 'patthana', '3_abh/patti1pu,3_abh/patti2pu,3_abh/patti3pu,3_abh/patdukpu')]


def pts_groups():
    """(collection, SC books, PTS files) for every PTS volume"""
    for coll, books, files in PTS:
        out = []
        for b in books.split(','):
            m = re.fullmatch(r'(dn|mn|sn|an)(\d+)(?:-(\d+))?', b)
            out += [f'{m.group(1)}{n}' for n in range(int(m.group(2)), int(m.group(3) or m.group(2)) + 1)] if m else [b]
        yield coll, out, [f + '.htm' for f in files.split(',')]


# ---------------------------------------------------------------- Khmer (Buddhist Institute, Phnom Penh 1929-1969)

# the Khmer volumes typed by Se Mong Ly (huggingface.co/datasets/siliconwat/khmer-tipitaka-transcription, CC0,
# transliterated to Roman there) and the SC books in them; the other volumes are scans only
def km_groups():
    return [
      ('vinaya', [b for b in VINAYA_BOOKS if '-vb-' in b], [1, 2, 3, 4, 5]), ('vinaya', ['pli-tv-kd'], [6, 7, 8, 9, 10, 11]),
      ('vinaya', ['pli-tv-pvr'], [12, 13]),
      ('dn', [f'dn{n}' for n in range(1, 14)], [14, 15]), ('dn', [f'dn{n}' for n in range(14, 24)], [16, 17]),
      ('dn', [f'dn{n}' for n in range(24, 35)], [18, 19]),
      ('mn', [f'mn{n}' for n in range(1, 51)], [20, 21, 22]), ('mn', [f'mn{n}' for n in range(51, 101)], [23, 24, 25]),
      ('an', ['an1', 'an2'], [40]), ('an', ['an3'], [41]), ('an', ['an4'], [42, 43]), ('an', ['an5'], [44, 45]),
      ('abhidhamma', ['ds'], [78, 79]), ('abhidhamma', ['vb'], [80, 81, 82]), ('abhidhamma', ['dt', 'pp'], [83]),
      ('abhidhamma', ['kv'], [84, 85, 86]),
    ] + km_yamaka()


def km_yamaka():
    """Yamaka vols. 87-90 (ya1-ya7: mūla … anusaya; citta, dhamma, indriya are not typed yet), cut at the
    edition's own end lines (…vāraṃ niṭṭhitaṃ, …yamakaṃ niṭṭhitaṃ): the vāras repeat each other nearly word for word,
    so without the cuts the text of one vāra settles in the next file. A volume given as (vol, after, until) is read
    from the line after `after` (from its start if None) to the line `until` (to its end if None)."""
    E = lambda w: rf'{w}\s*niṭṭhit'
    g = []
    def add(vols, pre):
        g.append(('abhidhamma', ['ya'], vols, pre))
    add([(87, None, E('mūlayamakaṃ'))], ['ya1.'])
    for n, name, vol in ((2, 'khandha', 87), (3, 'āyatana', 87), (5, 'sacca', 88), (6, 'saṅkhāra', 88)):
        prev = {2: E('mūlayamakaṃ'), 3: E('khandhayamakaṃ'), 5: E('dhātuyamakaṃ'), 6: E('saccayamakaṃ')}[n]
        add([(vol, prev, E('uppādanirodhavāraṃ'))], [f'ya{n}.1.', f'ya{n}.2.'] if n != 6 else ['ya6.1.', 'ya6.2.'])
        add([(vol, (prev, E('uppādanirodhavāraṃ')), E(f'{name}yamakaṃ'))], [f'ya{n}.3'])
    add([(88, None, E('dhātuyamakaṃ'))], ['ya4.'])
    add([(89, None, E('anusayavāraṃ'))], ['ya7.1', 'ya7.2.1'])
    add([(89, E('anusayavāraṃ'), E('sānusayavāraṃ'))], ['ya7.2.2'])
    add([(89, E('sānusayavāraṃ'), None)], ['ya7.2.3'])
    add([(90, None, E('pariññāvāraṃ'))], ['ya7.2.4'])
    add([(90, E('pariññāvāraṃ'), E('pahīnavāraṃ'))], ['ya7.2.5'])
    add([(90, E('pahīnavāraṃ'), E('uppajjanavāraṃ'))], ['ya7.2.6'])
    add([(90, E('uppajjanavāraṃ'), None)], ['ya7.2.7', 'ya7.2.8'])
    return g


def km_cut(seq, after, until):
    """the pages of a volume from the line after `after` to the line `until` (both matched at a line's start);
    `after` may be a tuple of lines met in that order"""
    trail = r'(pavattivāro|paṇṇattivāro)\s*\.?$'  # the label closing a vāra, written after its end line
    todo = [] if after is None else list(after) if isinstance(after, tuple) else [after]
    on, out, tail, skip = not todo, [], False, False
    for p, t in seq:
        body, sep, foot = t.partition('<hr>')
        keep, done, began = [], False, False
        for l in body.split('\n'):
            if not on:
                if re.match(todo[0], l.strip()):
                    todo.pop(0)
                    on = began = skip = not todo
                continue
            if skip and (not l.strip() or re.match(trail, l.strip())):
                continue
            skip = False
            if tail:
                if not l.strip() or re.match(trail, l.strip()):
                    keep.append(l)
                    continue
                done = True
                break
            keep.append(l)
            if until and re.match(until, l.strip()):
                tail = True
        if any(x.strip() for x in keep):
            out.append((p, '\n'.join(keep) + sep + foot, began))
        if done:
            break
    return out
KM_TITLE = re.compile(r'(sutt(a|am|o|anta|antam)|vagg(o|a)|kand(am|o|a)|khandhak(am|o|a)|nipat(o|a)|pannasak(am|o|a)?|'
                      r'bhanavar(am|o)|uddan(am|a|agatha|agathayo)|vibhang(o|a)|niddes(o|a)|(?<!vi)matika|bhag(o|a)|'
                      r'sikkhapad(am|a)|parajik(am|a)|sanghadises(o|a)|katha|kathavatthu|vatthu|pali|pakaran(am|a))$')


def km_opens(line):
    """a page that opens a sutta has its title on top, not a running head (mahānidānasuttaṃ dutiyaṃ)"""
    ws = [norm(w) for w in line.split() if norm(w)]
    title = r'(suttam|sutto|suttanto|suttantam|vaggo|kandam|khandhakam|nipato|pannasako)$'
    return len(ws) > 1 and bool(ordinal(ws[-1]) and re.search(title, ws[-2]) or  # mahānidānasuttaṃ dutiyaṃ
                                ordinal(ws[0]) and re.search(title, ws[-1]))  # dutiyaṃ sabbāsavasaṃvarasuttaṃ


def km_line(s):
    s = s.replace('\u17d4', '.').replace('\u0e2f', '.')  # Khmer and Thai full stop
    s = re.sub(r'a?\u17b9', 'iṃ', s).replace('\u17ba', 'īṃ')  # tasmaឹ: the sign iṃ typed after the vowel a
    s = re.sub(r'[\u1780-\u17ff]', '', s)  # a virama or vowel sign left in the transcription
    s = s.replace('bv', 'bb')  # ព្វ typed "bv"
    return s


def km_stream(pages_json, vols):
    """Khmer edition, typed (see KM): page number and running head dropped, a short line that is a title made a
    heading, paragraph numbers [n] kept as para refs, the footnotes ((n) in the text, under <hr>: o. = PTS, ma. =
    Burmese) as variant readings"""
    pages = collections.defaultdict(list)
    for v, p, t in json.load(open(pages_json, encoding='utf-8')):
        pages[v].append((p, t))
    st = Stream()
    found = []  # the footnotes met, by their index in the text's markers
    for spec in vols:
        v, after, until = spec if isinstance(spec, tuple) else (spec, None, None)
        seq = km_cut(sorted(pages[v]), after, until) if (after or until) else [(p, t, False) for p, t in sorted(pages[v])]
        whole = after is None  # a volume read from its start: its first page's title is a heading
        buf = []

        def flush():
            text = ' '.join(buf)
            buf.clear()
            for part in re.split(r'(?=\[\d+(?:-\d+)?\])', text):
                m = re.match(r'\s*\[(\d+(?:-\d+)?)\]\s*', part)
                part = part[m.end():] if m else part
                marks, out = [], ''
                for x in re.split(r'(\x00\d+\x00)', part):
                    if x.startswith('\x00'):
                        if found[int(x.strip('\x00'))]:
                            marks.append((len(out.rstrip()) - 1, 'note', found[int(x.strip('\x00'))]))
                    else:
                        out += x
                out = ' '.join(out.split())
                if not out:
                    continue
                marks = [(len(' '.join(out[:max(o, 0) + 1].split())) - 1, k, val) for o, k, val in marks]
                st.body(out, marks + ([(0, 'para', m.group(1))] if m else []))
        for pi, (p, t, midpage) in enumerate(seq):
            body, _, foot = t.partition('<hr>')
            notes = {}
            for f in foot.split('\n'):
                m = re.match(r'\s*(\d+)\s*\[(.*)\]', f)
                if m:
                    notes[m.group(1)] = ' '.join(km_line(m.group(2)).split()).rstrip('.')
            lines = [l.strip() for l in body.split('\n') if l.strip()]
            if lines and lines[0].isdigit() and not midpage:
                lines = lines[1:]
            if not midpage and lines and not lines[0].startswith('[') and len(lines[0].split()) <= 8 and not km_opens(lines[0]):
                if pi == 0 and whole:  # a volume's first page: not a running head but the book's title (abhidhammapiṭake), kept
                    flush()
                    st.heading(km_line(lines[0]).strip(), head_class(km_line(lines[0])))
                lines = lines[1:]  # running head
            first_raw = lines[0] if lines else None
            for l in lines:
                is_first = l is first_raw
                l = km_line(l)
                def mark(m):
                    found.append(notes.get(m.group(1) or m.group(2).translate(str.maketrans('¹²³⁴⁵⁶⁷⁸⁹⁰', '1234567890')), ''))
                    return f'\x00{len(found) - 1}\x00'
                l = re.sub(r'\s*(?:\((\d+)\)|⁽([¹²³⁴⁵⁶⁷⁸⁹⁰]+)⁾)', mark, l)
                l = re.sub(r'\s+([.?!,;:])', r'\1', l)
                ws = [norm(w) for w in l.split() if norm(w)]
                title = (not l.startswith('[') and 0 < len(ws) <= 6 and not re.search(r'[.?!]\W*$', l) and
                         (KM_TITLE.search(ws[-1]) or (len(ws) > 1 and ordinal(ws[-1]) and KM_TITLE.search(ws[-2]))
                          or 'namotassa' in ''.join(ws)))
                if midpage and is_first and re.fullmatch(r'\w+vāro', l.strip()):
                    title = True  # a vāra's opening label where a cut begins (pariññāvāro): its heading, not its text
                if title and not colophon(l):
                    flush()
                    st.heading(re.sub(r'\x00\d+\x00', '', l), head_class(l))
                else:
                    buf.append(l)
        flush()
    return st


# ---------------------------------------------------------------- Thai (Siam Rath 1927, E-Tipitaka palinew.sqlite)

TH_CONS = {'ก': 'k', 'ข': 'kh', 'ค': 'g', 'ฆ': 'gh', 'ง': 'ṅ', 'จ': 'c', 'ฉ': 'ch', 'ช': 'j',
           'ฌ': 'jh', 'ญ': 'ñ', 'ฎ': 'ṭ', 'ฏ': 'ṭ', 'ฐ': 'ṭh', 'ฑ': 'ḍ', 'ฒ': 'ḍh', 'ณ': 'ṇ',
           'ต': 't', 'ถ': 'th', 'ท': 'd', 'ธ': 'dh', 'น': 'n', 'ป': 'p', 'ผ': 'ph', 'พ': 'b',
           'ภ': 'bh', 'ม': 'm', 'ย': 'y', 'ร': 'r', 'ล': 'l', 'ว': 'v', 'ส': 's', 'ห': 'h',
           'ฬ': 'ḷ', 'อ': '', 'ด': 'd', 'ซ': 's', 'ฝ': 'f', 'ฟ': 'f', 'ฅ': 'kh', 'ฃ': 'kh', 'บ': 'b'}
TH_SIGNS = {'า': 'ā', 'ิ': 'i', 'ี': 'ī', 'ึ': 'iṃ', 'ุ': 'u', 'ู': 'ū', 'ั': 'a'}
TH_PRE = {'เ': 'e', 'โ': 'o'}
TH_VIRAMA, TH_NIGGAHITA = 'ฺ', 'ํ'


def th2ro(s):
    # peyyāla marks written as in ms: …pe…, …la…
    s = re.sub(r'\s*ฯ\s*(เป|ล|ป)\s*ฯ', lambda m: ' …%s… ' % {'เป': 'pe', 'ล': 'la', 'ป': 'pa'}[m.group(1)], s)
    s = s.replace('...', '…')
    s = re.sub(r'\s*ฯ', '.', s)
    out, pre, i, n = [], None, 0, len(s)
    while i < n:
        ch = s[i]
        if ch in TH_PRE:
            pre = TH_PRE[ch]
        elif ch in TH_CONS:
            out.append(TH_CONS[ch])
            nx = s[i + 1] if i + 1 < n else ''
            if nx in (TH_VIRAMA, '๎'):  # ๎ (yamakkan) marks a cluster like the pinthu
                i += 1
            elif nx in TH_SIGNS:
                out.append(TH_SIGNS[nx])
                i += 1
                pre = None
            else:
                out.append(pre or 'a')
                pre = None
        elif ch == TH_NIGGAHITA:
            out.append('ṃ')
        elif '๐' <= ch <= '๙':
            out.append(str(ord(ch) - ord('๐')))
        elif ch in ('่', '้', '๊', '๋', 'ๆ', '์', '็', TH_VIRAMA, '๎'):  # tone and Thai-only marks
            pass
        elif ch in TH_SIGNS:
            out.append(TH_SIGNS[ch])  # a sign with no consonant: its vowel
        elif ch == 'ฤ':
            out.append('ṛ')
        else:
            if pre:
                out.append(pre)
                pre = None
            out.append(ch)
        i += 1
    return ''.join(out)


# on the last word; strict endings, so verse words like vādapathātivattaṃ, vusitabrahmacariyo are no titles
TH_TITLE = re.compile(r'(sutt[a-z]*|jatak[a-z]*|vatthu|apadan[a-z]*|niddes[a-z]*|kath(a|am|o)?|panh[a-z]*'
                      r'|gath(a|ayo)|cariy(a|am)|vams(o|am)|uddes[a-z]*|path(o|am)|kand(a|am|o)|sikkhapad(a|am))$')
# a one-word line naming a section (Yamaka `anusayavāro`, Paṭṭhāna `paṭiccavāro`); not `bhāṇavāraṃ`, an end line,
# and not a verse line ending in -varo (Jātaka uddāna `mahaticamuyāva sigālavaro`)
TH_VARA = re.compile(r'(?!.*bhanavar)[a-z]{4,}var(o|am)')
TH_BODY_HEAD = re.compile(r'(tassuddan|tatruddan|uddanambhavati)')


def th_footnotes(footer):
    t = th2ro(re.sub(r'\s+', ' ', footer or '')).strip()
    fn = {}
    parts = re.split(r'(?:^|\s)(\d+)\s(?=\D)', t)
    for k in range(1, len(parts) - 1, 2):
        fn[parts[k]] = parts[k + 1].strip()
    return fn


def th_stream(db, volume):
    """volume: a Siam Rath volume or a list of them read as one text"""
    import sqlite3
    st = Stream()
    buf, mk = [], []

    def flush():
        if buf:
            st.body(' '.join(buf), list(mk))
        buf.clear()
        mk.clear()

    con = sqlite3.connect(db)
    vols = volume if isinstance(volume, list) else [volume]
    for volume, page, html, footer in con.execute(
            'select volume, page, html, footer from main where volume in (%s) order by volume, page'
            % ','.join('?' * len(vols)), vols):
        fn = th_footnotes(footer)
        html = re.sub(r'<span class="reference">([^<]*)</span>', r'<\1>', html)
        html = re.split(r'<br/>', html)[0]
        page_ref = f'sya{volume}.{page}'
        for raw in html.split('\r\n'):
            m = re.fullmatch(r'\s*<div class="center">(.*)</div>\s*', raw)
            line = th2ro(m.group(1) if m else raw)
            if m:
                line = re.sub(r'\s*<[^>]*>', '', line)  # footnote marks in a title line
            if not line.strip() or re.fullmatch(r'\s*_+\s*', line):
                continue
            cls = head_class(line) if m else None
            if m and (not line.rstrip().endswith('.') or 'namotassa' in norm(line)) \
                    and not TH_BODY_HEAD.search(norm(line)) \
                    and not (cls == 'sutta' and not TH_TITLE.search(norm(line.split()[-1]))
                             and not (len(line.split()) == 1 and TH_VARA.fullmatch(norm(line)))) \
                    and not colophon(line):  # centred verse lines and section end lines are text
                flush()
                st.heading(line, cls, [page_ref] if page_ref else [])
                page_ref = None
                continue
            if m or re.match(r'\s{4,}', raw):  # centred end line, paragraph [n], verse
                flush()
            line = ' '.join(line.split())
            joined = ' '.join(buf)
            glue = bool(buf) and joined.endswith('-') and line[:1].isalpha()  # word broken at line end
            base = len(joined) - 1 if glue else len(joined) + (1 if buf else 0)
            out, lmk, pos = [], [], 0
            for mm in re.finditer(r'\[(\d+(?:\s*-\s*\d+)?)\]\s*|\s*<([^>]*)>', line):
                out.append(line[pos:mm.start()])
                off = len(''.join(out))
                if mm.group(2) is not None and mm.group(0)[:1].isspace() and line[mm.end():mm.end() + 1].strip():
                    out.append(' ')  # keep the space the mark stood after
                if mm.group(1):
                    lmk.append((off, 'para', mm.group(1).replace(' ', '')))
                elif mm.group(2) in fn:
                    lmk.append((off, 'note', fn[mm.group(2)]))
                pos = mm.end()
            out.append(line[pos:])
            clean = ''.join(out)
            lead = len(clean) - len(clean.lstrip())
            clean = clean.strip()
            if page_ref:
                mk.append((base, 'pb', page_ref))
                page_ref = None
            mk.extend((base + max(0, o - lead), k, v) for o, k, v in lmk)
            if clean:
                if glue:
                    buf[-1] = buf[-1][:-1] + clean
                else:
                    buf.append(clean)
    flush()
    return st


# ---------------------------------------------------------------- Thai Pātimokkha (Mahāmakuṭa)

# Siam Rath has no Pātimokkha (none of its 45 volumes). Its Thai stand-in, in root/pli/th with a note: the
# Bhikkhupāṭimokkhapāli of Mahāmakuṭarājavidyālaya (preface of 18 May 1947; the 2nd printing made to agree with the
# recitation of Wat Bovoranives, the Dhammayut one), put online by uisp on Hugging Face (dataset
# dhamma-book-for-general-public, book 3: 03/03NNNN.csv, a CSV per page). Its Thai font wrote ญ and ฐ without their
# lower stroke as \x90 and \x80. Pages 1-5: the preliminaries; 7-18: Thai notes on the words to change for each
# uposatha and season (no text); 19-109: the Pātimokkha; 110-113: chants after it (no text). Thai words (the
# responses `(รับพร้อมกันว่า …)`, notes) are left out by the letters and signs Pali in Thai script has no use for.
MBU_PM_PAGES = list(range(1, 6)) + list(range(19, 110))
# Pali words the OCR wrote with a Thai-only sign (์ for ํ, ำ for ํ, ใน for โก): read before the Thai filter
MBU_PM_TH_FIXES = [('อธิกรณ์', 'อธิกรณํ'), ('อวจนีย์', 'อวจนียํ'), ('นิสฺสคฺคิย์', 'นิสฺสคฺคิยํ'), ('ปาจิตฺติย์', 'ปาจิตฺติยํ'),
                   ('ในสิยมิสฺสกํ', 'โกสิยมิสฺสกํ'), (' ตำ ', ' ตํ ')]
TH_ONLY = re.compile('[ดบซฝฟศษฮะัำืแใไ'
                     '็-์]')


# Misreadings of the OCR of the Mahāmakuṭa Pātimokkha (uisp CSVs), not readings of the book: a letter lost, added or
# misread (ฆ for ฑ in piṇḍapātaṃ, a lost phinthu in paṭinissajjeyya), checked against the rule in the Vibhaṅga and VRI.
# Vowel length and forms the text keeps throughout (desissāmīti 15x, kavaḷa, pāṭimokkha) are left as printed.
MBU_PM_FIXES = [(w, r) for w, r in (
    ('sikākhāsājīva', 'sikkhāsājīva'), ('barhmacāriṃ', 'brahmacāriṃ'), ('adhakaraṇaṃ', 'adhikaraṇaṃ'),
    ('selamattaṃ', 'lesamattaṃ'), ('tiṭiṭhayya', 'tiṭṭheyya'), ('sammodanāno', 'sammodamāno'),
    ('sammodanāmo', 'sammodamāno'), ('paṭinissajajeyya', 'paṭinissajjeyya'), ('avissajajetvā', 'avissajjetvā'),
    ('nisajajaṃ', 'nisajjaṃ'), ('paṭipajijeyya', 'paṭipajjeyya'), ('ekadidhānamaggaṃ', 'ekaddhānamaggaṃ'),
    ('pugagalo', 'puggalo'), ('paṭiggahetivā', 'paṭiggahetvā'), ('samamubhāsiyamānā', 'samanubhāsiyamānā'),
    ('aññaññevacanena', 'aññamaññavacanena'), ('āsine', 'āsane'), ('vadeyay', 'vadeyya'),
    ('akāsacīvaraṃ', 'akālacīvaraṃ'), ('addissa', 'uddissa'), ('kusasaṃ', 'kusalaṃ'), ('atathaṃ', 'atthaṃ'),
    ('eḷakalomamānaṃ', 'eḷakalomānaṃ'), ('pakiggahetvā', 'paṭiggahetvā'), ('samdhiṃ', 'saddhiṃ'),
    ('bhahagavā', 'bhagavā'), ('ratanasamātaṃ', 'ratanasammataṃ'), ('paṭidetetabbaṃ', 'paṭidesetabbaṃ'),
    ('nisīdisusāmīti', 'nisīdissāmīti'), ('nisadassāmīti', 'nisīdissāmīti'), ('piṇghapātaṃ', 'piṇḍapātaṃ'),
    ('kheḷa vā', 'kheḷaṃ vā'), ('acchādekatha ubhoṅa', 'acchādetha ubho va'), ('dvittipatitapūrā', 'dvittipattapūrā'),
    ('anāpucachā', 'anāpucchā'), ('pucachāmi', 'pucchāmi'), ('pariniṭaṭhitattā', 'pariniṭṭhitattā'),
    ('parisudadhā', 'parisuddhā'), ('pañcakakhattuṃ', 'pañcakkhattuṃ'), ('piṇḍukikhepakaṃ', 'piṇḍukkhepakaṃ'),
    ('sudadhakāḷakānaṃ', 'suddhakāḷakānaṃ'), ('uddiṭaṭhaṃ', 'uddiṭṭhaṃ'), ('kaccitatha', 'kaccittha'),
    ('sikikhā', 'sikkhā'), ('paṭiggahetabhaṃ', 'paṭiggahetabbaṃ'), ('sametāyasumā', 'sametāyasmā'), ('evavañca', 'evañca'))]


def mbu_pm_stream(src):
    import csv
    st = Stream()
    buf, mk = [], []

    def flush():
        if buf:
            st.body(' '.join(buf), list(mk))
        buf.clear()
        mk.clear()

    prelim, prelim_refs = [], []  # pages 1-5 up to the request to recite: the Thai preliminaries, prose where ms has verses

    for page in MBU_PM_PAGES:
        f = os.path.join(src, f'03{page:04d}.csv')
        page_ref = f'mbu-pm.{page}'
        for row in csv.DictReader(open(f, encoding='utf-8-sig')):
            t = row['Text'].replace('\x90', 'ญ').replace('\x80', 'ฐ')
            t = re.sub(r'<SUP>.*?</SUP>|<[^>]*>', ' ', t)
            t = ' ' + t + ' '
            for wrong, right in MBU_PM_TH_FIXES:
                t = t.replace(wrong, right)
            # the responses, in Thai; a bracket with Pali only (p70 `(เอวํ วเทยฺย)`) is text
            t = re.sub(r'\([^)]*\)?', lambda b: ' ' if TH_ONLY.search(b.group(0)) or not re.search(r'[ก-ฮ]', b.group(0))
                       else ' ' + b.group(0).strip('()') + ' ', t)
            t = ' '.join(w for w in t.split() if not TH_ONLY.search(w))
            line = ' '.join(th2ro(t).replace('"', '').split())
            for wrong, right in MBU_PM_FIXES:
                line = line.replace(wrong, right)
            m = re.match(r'(\d+)\.\s*', line)
            if m:  # a rule's number
                flush()
                line = line[m.end():]
            if not re.search(r'[^\W\d_]', line):
                continue
            if page == 1 and row['LineNumber'] == '001' or re.match(r'namotassa|sammasambuddhassa$', norm(line)):
                st.heading(line, 'above', [page_ref] if page_ref else [])  # the book's title, namo tassa (2 lines)
                page_ref = None
                continue
            if prelim is not None and page <= 5:
                if norm(line).startswith('pubbakaranapubbakiccani'):  # the request, ms 4.1: text again
                    st.body(' '.join(prelim), [(0, 'pb', r) for r in prelim_refs], block=True)
                    prelim = None
                else:
                    if page_ref:
                        prelim_refs.append(page_ref)
                        page_ref = None
                    if prelim and prelim[-1].endswith('-') and line[:1].isalpha():
                        prelim[-1] = prelim[-1][:-1] + line
                    else:
                        prelim.append(line)
                    continue
            if colophon(line):  # an end line ("nidānuddeso niṭṭhito.") is an entry of its own
                flush()
            joined = ' '.join(buf)
            glue = bool(buf) and joined.endswith('-') and line[:1].isalpha()  # word broken at line end
            base = len(joined) - 1 if glue else len(joined) + (1 if buf else 0)
            if m:
                mk.append((base, 'para', m.group(1)))
            if page_ref:
                mk.append((base, 'pb', page_ref))
                page_ref = None
            if glue:
                buf[-1] = buf[-1][:-1] + line
            else:
                buf.append(line)
            if re.search(r'[.?]$', line):
                flush()
    flush()
    return st


# SC reference has no sya marks for these; volumes checked against the nipāta titles in palinew.sqlite
SYA_VOLUME = {'an5': 22, 'an6': 22, 'an7': 23, 'an9': 23}


def sya_volumes(ref_dir, coll, book):
    """all Siam Rath volumes a SC book is printed in"""
    if book in SYA_VOLUME:
        return {SYA_VOLUME[book]}
    vols = set()
    for f in ms_files(ref_dir, coll, book, suffix='_reference.json'):
        for v in json.load(open(f, encoding='utf-8')).values():
            vols.update(int(m) for m in re.findall(r'\bsya(\d+)\.', v))
    return vols


def sya_volume(ref_dir, coll, book):
    """Siam Rath volume of a SC book, from SC reference 'syaV.P' marks."""
    if book in SYA_VOLUME:
        return SYA_VOLUME[book]
    for f in ms_files(ref_dir, coll, book, suffix='_reference.json'):
        for v in json.load(open(f, encoding='utf-8')).values():
            m = re.search(r'\bsya(\d+)\.', v)
            if m:
                return int(m.group(1))
    return None


# ---------------------------------------------------------------- ms

FLAT = ('dn', 'mn')  # SC keeps these as one file per sutta, no book folder


def ms_files(ms_dir, coll, book, suffix='_root-pli-ms.json'):
    """ms_dir: the sutta folder of root/ or reference/; Vinaya and Abhidhamma files are in the folders beside it"""
    if coll in ('vinaya', 'abhidhamma'):
        fs = [f for f in glob.glob(os.path.join(os.path.dirname(ms_dir.rstrip('/')), coll, '**', book + '*' + suffix),
                                   recursive=True)
              if re.fullmatch(re.escape(book) + r'[\d.-]*', os.path.basename(f)[:-len(suffix)])]
        return sorted(fs, key=lambda f: [int(x) for x in re.findall(r'\d+', os.path.basename(f)[len(book):])])
    if coll in FLAT:
        f = os.path.join(ms_dir, coll, book + suffix)
        return [f] if os.path.exists(f) else []
    fs = glob.glob(os.path.join(ms_dir, coll, book, '**', '*' + suffix), recursive=True)

    def key(f):
        b = os.path.basename(f).split('_')[0][len(book):]
        return [int(x) for x in re.findall(r'\d+', b)]
    return sorted(fs, key=key)


def is_subhead(k):
    """an ms subheading / number segment inside the text: the last level is 0 (an1.2:1.0, dn16:1.4.0)"""
    parts = k.split(':')[1].split('.')
    return parts[0] != '0' and '0' in parts[1:]  # an1.2:1.0, dn16:1.4.0, dn1:1.28.0.2


def sutta_of(k):
    return k.split(':')[0]


def header_slots(keys, texts=None):
    """per sutta: its 0.x keys and a leading N.0 key (sutta number) before the first body key.
    A 0.x that is a sentence (Vinaya sk1:0.6 "Ime kho panāyasmanto sekhiyā dhammā uddesaṁ āgacchanti.") is text."""
    slots, started = collections.OrderedDict(), set()
    for k in keys:
        s, seg = k.split(':')
        sl = slots.setdefault(s, [])
        if s in started:
            continue
        t = (texts or {}).get(k, '').strip()
        if len(t.split()) >= 5 and t[-1:] in '.?—':
            started.add(s)
        elif seg.startswith('0.') or re.fullmatch(r'\d+\.0', seg):
            sl.append(k)
        else:
            started.add(s)
    return slots


# ---------------------------------------------------------------- alignment

def lis(pairs):
    """longest increasing subsequence on j of pairs sorted by i."""
    tails, tails_j, prev = [], [], [None] * len(pairs)
    for k, (_, j) in enumerate(pairs):
        x = bisect.bisect_left(tails_j, j)
        if x == len(tails):
            tails.append(k)
            tails_j.append(j)
        else:
            tails[x], tails_j[x] = k, j
        prev[k] = tails[x - 1] if x else None
    out, k = [], tails[-1] if tails else None
    while k is not None:
        out.append(pairs[k])
        k = prev[k]
    return out[::-1]


def patience(a, b, weak=frozenset(), weak_b=frozenset()):
    """order-preserving word matches [(i, j)]: anchors on words unique in both ranges
    (robust to repeated formulas), difflib only inside small gaps without anchors."""
    out, stack = [], [(0, len(a), 0, len(b))]
    while stack:
        alo, ahi, blo, bhi = stack.pop()
        if alo >= ahi or blo >= bhi:
            continue
        # extend equal head / tail
        while alo < ahi and blo < bhi and a[alo] == b[blo]:
            out.append((alo, blo)); alo += 1; blo += 1
        while alo < ahi and blo < bhi and a[ahi - 1] == b[bhi - 1]:
            out.append((ahi - 1, bhi - 1)); ahi -= 1; bhi -= 1
        if alo >= ahi or blo >= bhi:
            continue
        anchors, n = gram_anchors(a, b, alo, ahi, blo, bhi, weak, weak_b)
        if not anchors:
            if (ahi - alo) * (bhi - blo) <= 4_000_000:
                sm = difflib.SequenceMatcher(None, a[alo:ahi], b[blo:bhi], autojunk=False)
                for i, j, m in sm.get_matching_blocks():
                    out.extend((alo + i + k, blo + j + k) for k in range(m))
            continue
        pi, pj = alo, blo
        for i, j in anchors:
            if i < pi or j < pj:  # overlapping n-grams
                continue
            stack.append((pi, i, pj, j))
            out.extend((i + k, j + k) for k in range(n))
            pi, pj = i + n, j + n
        stack.append((pi, ahi, pj, bhi))
    return sorted(out)


def gram_anchors(a, b, alo, ahi, blo, bhi, weak=frozenset(), weak_b=frozenset()):
    """anchors for one gap: words, then 2-, 3-, 5-word runs that occur once on both sides; in texts made
    of one repeated formula (SN 34) none may, then words occurring the same few times on both sides are
    paired in order; in a gap too long for difflib, runs of 8, 13, 21 words first. -> (LIS of (i, j) pairs, run length)"""
    for n in (1, 2, 3, 5, 8, 13, 21):  # long runs: formulas repeated with one word changed (kd9 Campeyya)
        if n > 5 and (ahi - alo) * (bhi - blo) <= 4_000_000:
            break
        ga = [tuple(a[i:i + n]) for i in range(alo, ahi - n + 1)]
        gb = [tuple(b[j:j + n]) for j in range(blo, bhi - n + 1)]
        ca, cb = collections.Counter(ga), collections.Counter(gb)
        posb = {g: blo + k for k, g in enumerate(gb) if cb[g] == 1}
        pairs = [(alo + k, posb[g]) for k, g in enumerate(ga) if ca[g] == 1 and g in posb
                 and not any(alo + k + x in weak or posb[g] + x in weak_b for x in range(n))]
        # an edition end line and an ms subheading repeat a title (kd11:1.0.1 "1. Tajjanīyakamma"): no anchor
        if (ahi - alo) * (bhi - blo) > 4_000_000:  # a long gap: a pair far from its place on the other side is
            near = [(i, j) for i, j in pairs  # a look-alike line (kd13 "(yathā heṭṭhā tathā vitthāretabbaṁ)")
                    if abs((i - alo) / (ahi - alo) - (j - blo) / (bhi - blo)) <= 0.35]
            pairs = near or pairs
        anchors = lis(pairs)
        if anchors:
            return anchors, n
    if (ahi - alo) * (bhi - blo) <= 4_000_000:
        return [], 1
    ca, cb = collections.Counter(a[alo:ahi]), collections.Counter(b[blo:bhi])
    seen, posb = collections.Counter(), collections.defaultdict(list)
    for j in range(blo, bhi):
        posb[b[j]].append(j)
    pairs = []
    for i in range(alo, ahi):
        w = a[i]
        if ca[w] == cb[w] <= 8:
            pairs.append((i, posb[w][seen[w]]))
            seen[w] += 1
    return lis(pairs), 1


def head_key(text):
    """one anchor word for a title line: digits dropped, words joined, endings cut
    ("10. Nandiyasuttaṃ" ~ "Nandiyasutta", "1. naḷavaggo" ~ "1. Naḷavagga")."""
    w = norm(re.sub(r'[\d.\-–]+', ' ', text))
    w = re.sub(r'm$', '', w)
    w = re.sub(r'[aiueo]$', '', w)
    return '#' + w if len(w) > 3 else None


ORDINALS = ['patham', 'dutiy', 'tatiy', 'catutth', 'pancam', 'chatth', 'sattam', 'attham',
            'navam', 'dasam', 'ekadasam', 'dvadasam', 'terasam', 'cuddasam', 'pannarasam',
            'solasam', 'sattarasam', 'attharasam']
ORD_RE = re.compile(r'^(%s)(o|am|a|e)?$' % '|'.join(ORDINALS))


def ordinal(word):
    m = ORD_RE.match(norm(word))
    return str(ORDINALS.index(m.group(1)) + 1) if m else None


def vagga_num(text):
    if not re.search(r'vagg|peyyal', norm(text)):
        return None
    m = re.match(r'\s*\[?(\d+)\.', text)
    if m:
        return m.group(1)
    return next((ordinal(w) for w in text.split()[1:] if ordinal(w)), None)  # "naḷavaggo paṭhamo"


def title_keys(text, vn):
    words = text.split()
    texts = [text]
    if len(words) > 1 and ordinal(words[0]):  # "paṭhamaṃ oghataraṇasuttaṃ"
        texts.append(' '.join(words[1:]))
    keys = []
    for t in texts:
        hk = head_key(t)
        if hk:
            keys += [hk, f'{hk}/{vn}'] if vn else [hk]
    return keys


def spacing(A, B):
    """Word pairs of a gap where the two texts space compounds differently (`yoniso manasikāro`,
    ms `yonisomanasikāro`): edit distance where 2 or 3 words joined equal one word at no cost.
    -> (words matched, B index per A word) or None when nothing joins or matches."""
    n, m = len(A), len(B)
    if not n or not m or n * m > 4000:
        return None
    INF = 1 << 30
    cost = [[INF] * (m + 1) for _ in range(n + 1)]
    back = [[None] * (m + 1) for _ in range(n + 1)]
    cost[0][0] = 0
    for i in range(n + 1):
        for j in range(m + 1):
            c = cost[i][j]
            if c == INF:
                continue
            steps = []
            if i < n and j < m:
                steps.append((1, 1, 0 if A[i] == B[j] else 1))
            for w in (2, 3):
                if i + w <= n and j < m and ''.join(A[i:i + w]) == B[j]:
                    steps.append((w, 1, 0))
                if j + w <= m and i < n and A[i] == ''.join(B[j:j + w]):
                    steps.append((1, w, 0))
            if i < n:
                steps.append((1, 0, 1))
            if j < m:
                steps.append((0, 1, 1))
            for di, dj, dc in steps:
                if c + dc < cost[i + di][j + dj]:
                    cost[i + di][j + dj] = c + dc
                    back[i + di][j + dj] = (di, dj, dc)
    pairs, got, i, j = [None] * n, 0, n, m
    while i or j:
        di, dj, dc = back[i][j]
        i, j = i - di, j - dj
        for k in range(di):
            pairs[i + k] = j if dj else None
        if di and dj and not dc:
            got += di
    if not got:
        return None
    last = next((p for p in pairs if p is not None), 0)
    for k in range(n):  # words only the edition has go with the word before
        if pairs[k] is None:
            pairs[k] = last
        last = pairs[k]
    return got, pairs


def pe_expanded(segs):
    """ms words of each segment for matching, `…pe…` read as the words it stands for: the stretch between the words
    around it at their last earlier occurrence in the same sutta. Editions that print a repeat in full (PTS mn60:7.2
    `Tatra gahapatayo … evaṃdiṭṭhino: Na-tthi dinnaṃ … pavedentīti, tesam-etaṃ`, ms `‘natthi dinnaṁ …pe… ye imañca
    lokaṁ`) otherwise match the full ms text of the first occurrence and pull the block between them into one
    segment. Only for the matching: the edition text and its placement rules are not touched. -> [[norm words]]"""
    out, flat, cur = [], [], None
    for k, t in segs:
        if sutta_of(k) != cur:
            cur, flat = sutta_of(k), []
        ws = [norm(w) for w in t.split() if norm(w)]
        new = []
        for p, w in enumerate(ws):
            if w != 'pe':
                new.append(w)
                continue
            pre, post = ws[max(0, p - 2):p], [x for x in ws[p + 1:p + 3] if x != 'pe']
            gap = None
            if pre and post and len(pre) + len(post) >= 3:
                for x in range(len(flat) - len(pre), -1, -1):
                    if flat[x:x + len(pre)] == pre:
                        a = x + len(pre)
                        y = next((y for y in range(a + 1, min(a + 300, len(flat) - len(post) + 1))
                                  if flat[y:y + len(post)] == post), None)
                        if y is not None and 'pe' not in flat[a:y]:
                            gap = flat[a:y]
                        break
            new.extend(gap if gap else [w])
        flat.extend(ws)
        out.append(new)
    return out


def align(toks, segs, slots_before=None, with_matched=False, pe=False):
    """toks: edition Tok list; segs: [(key, text)] body segments;
    slots_before: {body seg index: [ms header texts]} used as title anchors.
    -> seg index per tok, match ratio."""
    b, bseg = [], []
    exp = pe_expanded(segs) if pe else [[norm(w) for w in t.split() if norm(w)] for _, t in segs]
    for si, (_, t) in enumerate(segs):
        hs = (slots_before or {}).get(si, [])
        if hs:
            vn = next((vagga_num(h) for h in hs if vagga_num(h)), None)
            for hk in title_keys(hs[-1], vn):
                b.append(hk)
                bseg.append(si)
        for nw in exp[si]:
            b.append(nw)
            bseg.append(si)
    idx, a, vn = [], [], None
    for i, t in enumerate(toks):
        for c, h in t.heads:
            if c == 'vagga' and vagga_num(h):
                vn = vagga_num(h)
            if c == 'sutta':
                for hk in title_keys(h, vn):
                    idx.append(-1)
                    a.append(hk)
        if t.norm:
            idx.append(i)
            a.append(t.norm)
    out = [None] * len(toks)
    if not b:
        return [0] * len(toks), 0.0
    matches = patience(a, b, {k for k, i in enumerate(idx) if i >= 0 and toks[i].end},
                       {j for j, si in enumerate(bseg) if not b[j].startswith('#') and (
                           is_subhead(segs[si][0]) or len(segs[si][1].split()) <= 6 and colophon(segs[si][1]))})
    ops = []
    pi = pj = 0
    for i, j in matches + [(len(a), len(b))]:
        if i > pi or j > pj:
            ops.append(('replace' if i > pi and j > pj else 'delete' if i > pi else 'insert', pi, i, pj, j))
        if i < len(a):
            ops.append(('equal', i, i + 1, j, j + 1))
        pi, pj = i + 1, j + 1
    matched = set()

    def starts(k):
        return idx[k] < 0 or bool(toks[idx[k]].heads) or toks[idx[k]].para is not None

    equal = 0
    for op, i1, i2, j1, j2 in ops:
        if op == 'equal':
            equal += i2 - i1
            for k in range(i2 - i1):
                if idx[i1 + k] >= 0:
                    out[idx[i1 + k]] = bseg[j1 + k]
                    matched.add(idx[i1 + k])
                else:
                    equal -= 1  # title anchors are not edition words
        elif op == 'replace':
            # where a sutta boundary of ms falls in or right after the block, the edition words from its
            # heading or, failing that, its new paragraph on, open the next sutta; both sides are split there
            prev_s = sutta_of(segs[bseg[j1 - 1]][0]) if j1 > 0 else None
            jc = next((j for j in range(j1, min(j2 + 1, len(b))) if sutta_of(segs[bseg[j]][0]) != prev_s), None)
            cut = i2
            if jc is not None and j1 > 0:
                cut = next((k for k in range(i1, i2) if starts(k)), i2)
            else:
                jc = j2
                fit = spacing(a[i1:i2], b[j1:j2])
                if fit:
                    got, pairs = fit
                    equal += got
                    for k, j in enumerate(pairs):
                        if idx[i1 + k] >= 0:
                            out[idx[i1 + k]] = bseg[j1 + j]
                    continue
            for k in range(i1, i2):
                if idx[k] < 0:
                    continue
                if k < cut:
                    j = j1 + (k - i1) * (jc - j1) // (cut - i1) if jc > j1 else max(j1 - 1, 0)
                else:
                    j = jc + (k - cut) * (j2 - jc) // (i2 - cut) if j2 > jc else min(jc, len(b) - 1)
                out[idx[k]] = bseg[j]
        elif op == 'insert':  # ms words the edition does not have
            continue
        else:  # 'delete': edition words ms does not have
            ent = lambda k: toks[idx[k]].entry if idx[k] >= 0 else -k - 1
            whole = (i1 == 0 or ent(i1 - 1) != ent(i1)) and (i2 == len(a) or ent(i2) != ent(i2 - 1))
            nxt = bseg[j1] if j1 < len(b) else bseg[j1 - 1]
            prv = bseg[j1 - 1] if j1 > 0 else nxt
            boundary = sutta_of(segs[prv][0]) != sutta_of(segs[nxt][0])
            if not boundary and nxt != prv and is_subhead(segs[nxt][0]):
                nxt = prv  # an ms subheading segment (dn8:5.0) takes no edition text it lacks
            cut = next((k for k in range(i1, i2) if starts(k) if boundary or idx[k] < 0 or toks[idx[k]].heads), i2)
            # the edition opens the next sutta right after these words: they close the previous one
            closes = boundary and cut == i2 and i2 < len(a) and starts(i2) and j1 > 0
            for k in range(i1, i2):
                if idx[k] >= 0:
                    if boundary and j1 > 0:  # sutta boundary: split at the edition's own start of the next sutta
                        out[idx[k]] = prv if closes or k < cut else nxt
                    else:
                        out[idx[k]] = nxt if (whole or j1 == 0 or k >= cut) else prv
    last = None
    for i in range(len(toks)):
        if out[i] is None:
            out[i] = last
        last = out[i]
    first = next((x for x in out if x is not None), 0)
    out = [first if x is None else x for x in out]
    for i in range(1, len(out)):  # keep order monotonic
        if out[i] < out[i - 1]:
            out[i] = out[i - 1]
    # edition words that are, word for word, an ms segment left empty right before (or after) their segment go
    # there: VRI prints "Ime kho panāyasmanto … āgacchanti." after the title, BJT before it (pc1:1.0.2)
    seg_words = [[w for w in map(norm, t.split()) if w] for _, t in segs]
    runs = collections.defaultdict(list)
    for i, si in enumerate(out):
        if toks[i].norm:
            runs[si].append(i)
    for si in sorted(runs):
        got = runs[si]
        for j in range(si - 1, max(-1, si - 4), -1):  # leading words -> an empty segment before
            if runs.get(j) or sutta_of(segs[j][0]) != sutta_of(segs[si][0]):
                break
            w = seg_words[j]
            if w and len(w) < len(got) and [toks[i].norm for i in got[:len(w)]] == w:
                for i in range(got[0], got[len(w) - 1] + 1):
                    out[i] = j
                runs[j], got = got[:len(w)], got[len(w):]
                runs[si] = got
                break
        for j in range(si + 1, min(len(segs), si + 4)):  # trailing words -> an empty segment after
            if runs.get(j) or sutta_of(segs[j][0]) != sutta_of(segs[si][0]):
                break
            w = seg_words[j]
            if w and len(w) < len(got) and [toks[i].norm for i in got[-len(w):]] == w:
                last = got[-len(w)]
                for i in range(last, len(toks)):
                    if out[i] != si:
                        break
                    out[i] = j
                runs[j], runs[si] = got[-len(w):], got[:-len(w)]
                break
    # an ms subheading inside a sutta (dn8:5.0, "N.0 Tassuddānaṁ") keeps only edition words that match it;
    # the rest is the end of the previous segment (vagga end lines, readings ms lacks)
    sub = {si for si, (k, _) in enumerate(segs) if is_subhead(k)
           and si > 0 and sutta_of(segs[si - 1][0]) == sutta_of(k)}
    i = 0
    while i < len(toks):  # move the words before the first one that matches (all, if none does)
        if out[i] in sub:
            j = i
            while j < len(toks) and out[j] == out[i] and j not in matched and not toks[j].heads:
                j += 1
            seg = out[i]
            for k in range(i, j):
                out[k] = seg - 1
            while j < len(toks) and out[j] == seg:
                j += 1
            i = j
        else:
            i += 1
    ratio = equal / max(1, sum(1 for x in idx if x >= 0))
    return (out, ratio, matched) if with_matched else (out, ratio)


def reordered(toks, body):
    """suttas the edition prints in another order (BJT Jātaka: Khaṇḍahāla = ms ja544 right after Nimi ja541):
    the edition's text is cut at its own sutta titles, each block goes to the ms sutta whose rare words it has;
    a block whose sutta gets no block in the common order is that sutta. -> [(lo, hi, ms body indices)]"""
    by = collections.OrderedDict()
    for si, (k, _) in enumerate(body):
        by.setdefault(sutta_of(k), []).append(si)
    starts = [i for i, t in enumerate(toks) if any(c == 'sutta' for c, _ in t.heads)]
    if len(by) < 3 or len(starts) < 3:
        return []
    order = {s: n for n, s in enumerate(by)}
    words = {s: {w for si in ix for w in map(norm, body[si][1].split()) if len(w) >= 4} for s, ix in by.items()}
    df = collections.Counter(w for ws in words.values() for w in ws)
    where = collections.defaultdict(list)
    for s_, ws in words.items():
        for w in ws:
            if df[w] <= 20:
                where[w].append(s_)
    bounds = sorted({0, len(toks), *starts})
    blocks = []
    for lo, hi in zip(bounds, bounds[1:]):
        sc = collections.Counter()
        for w in {t.norm for t in toks[lo:hi] if len(t.norm) >= 4}:
            for s_ in where.get(w, ()):
                sc[s_] += 1 / df[w]
        top = sc.most_common(2) + [(None, 0)] * 2
        size = sum(1 for t in toks[lo:hi] if t.norm)
        sure = top[0][1] >= 3 and top[0][1] >= 5 * top[1][1] and size >= 200  # ja544: 331 against 22
        blocks.append((lo, hi, top[0][0] if sure else None))
    sure = [(n, order[s_]) for n, (_, _, s_) in enumerate(blocks) if s_]
    keep = set(n for n, _ in lis_nondecreasing(sure))
    covered = {blocks[n][2] for n in keep}
    moves = []
    for n, (lo, hi, s_) in enumerate(blocks):
        if s_ and n not in keep and s_ not in covered:
            if moves and moves[-1][2] == s_ and moves[-1][1] == lo:
                moves[-1] = (moves[-1][0], hi, s_)
            else:
                moves.append((lo, hi, s_))
    return [(lo, hi, by[s_]) for lo, hi, s_ in moves]


def lis_nondecreasing(pairs):
    """longest run of (n, v) pairs with v not decreasing"""
    import bisect
    tails, prev, at = [], [None] * len(pairs), []
    for k, (_, v) in enumerate(pairs):
        p = bisect.bisect_right(tails, v)
        if p == len(tails):
            tails.append(v)
            at.append(k)
        else:
            tails[p] = v
            at[p] = k
        prev[k] = at[p - 1] if p else None
    out, k = [], at[-1] if at else None
    while k is not None:
        out.append(pairs[k])
        k = prev[k]
    return out[::-1]


def align_book(toks, body, before):
    """align(); suttas the edition prints elsewhere (reordered()) are aligned on their own. Words keep their
    order inside every sutta. -> (seg index per tok, match ratio, matched toks)"""
    moves = reordered(toks, body)
    if not moves:
        return align(toks, body, before, with_matched=True)
    gone_t = {i for lo, hi, _ in moves for i in range(lo, hi)}
    gone_s = {si for _, _, ix in moves for si in ix}
    keep_t = [i for i in range(len(toks)) if i not in gone_t]
    keep_s = [si for si in range(len(body)) if si not in gone_s]
    pos = {si: k for k, si in enumerate(keep_s)}
    a, score, m = align([toks[i] for i in keep_t], [body[si] for si in keep_s],
                        {pos[si]: h for si, h in (before or {}).items() if si in pos}, with_matched=True)
    assign = [None] * len(toks)
    for k, i in enumerate(keep_t):
        assign[i] = keep_s[a[k]]
    matched = {keep_t[k] for k in m}
    for lo, hi, ix in moves:
        sub, _, sm = align(toks[lo:hi], [body[si] for si in ix],
                           {0: before[ix[0]]} if before and ix[0] in before else {}, with_matched=True)
        for k, x in enumerate(sub):
            assign[lo + k] = ix[x]
        matched |= {lo + k for k in sm}
    return assign, score, matched


def glued_segs(toks, body, assign, lo, hi, ix):
    """ms text segments of one sutta that got no edition word while a segment of the same sutta holds
    much more than its ms text: the edition text of several segments glued into one."""
    got = collections.Counter(assign[i] for i in range(lo, hi) if toks[i].norm)
    msw = {si: sum(1 for w in body[si][1].split() if norm(w)) for si in ix}
    empty = [si for si in ix if msw[si] and not got[si] and not is_subhead(body[si][0])]
    over = [si for si in ix if got[si] > 2 * msw[si] + 8]
    return empty if over else []


def realign_glued(toks, body, before, assign, matched):
    """Each sutta where the book-wide alignment glued segments (glued_segs) is aligned again on its own.
    Book-wide, a word unique in the whole volume is an anchor even where the edition prints two near-equal
    lines in the other order: sn35.229 ms 1.6 ends `nātivattati`, 2.3 `nātivattatīti`, BJT the other way round,
    and the crossing anchor put BJT 1.6-2.3 all into 1.6 with 2.1-2.3 empty. Inside one sutta the words of the
    lines between (`jivhāviññeyyā`, `manoviññeyyā`) outnumber it. The sutta's result is kept only when it leaves
    fewer segments empty and matches no fewer words. -> number of suttas realigned"""
    spans = {}
    for i, si in enumerate(assign):
        s = sutta_of(body[si][0])
        lo, hi = spans.get(s, (i, i))
        spans[s] = (min(lo, i), max(hi, i + 1))
    segs_of = collections.defaultdict(list)
    for si, (k, _) in enumerate(body):
        segs_of[sutta_of(k)].append(si)
    done = 0
    for s, (lo, hi) in spans.items():
        ix = segs_of[s]
        if any(sutta_of(body[assign[i]][0]) != s for i in range(lo, hi)):
            continue  # not one contiguous run of words
        old = glued_segs(toks, body, assign, lo, hi, ix)
        if not old:
            continue
        sub, _, sm = align(toks[lo:hi], [body[si] for si in ix],
                           {0: before[ix[0]]} if before and ix[0] in before else {}, with_matched=True)
        new_assign = list(assign)
        for k, x in enumerate(sub):
            new_assign[lo + k] = ix[x]
        empty = lambda a: sum(1 for si in ix if any(body[si][1].split()) and not is_subhead(body[si][0])
                              and not any(a[i] == si and toks[i].norm for i in range(lo, hi)))
        old_m = sum(1 for i in range(lo, hi) if i in matched)
        if empty(new_assign) < empty(assign) and len(sm) >= old_m:
            assign[lo:hi] = new_assign[lo:hi]
            matched -= set(range(lo, hi))
            matched |= {lo + k for k in sm}
            done += 1
    return done


def realign_pe(toks, body, before, assign, matched):
    """Each sutta whose ms text has `…pe…` is aligned again on its own with the peyyāla read as its words
    (pe_expanded): PTS mn60 prints in full what ms 7.2, 10.2 abbreviate, and book-wide that full text matched the
    first occurrence (5.2), the paragraphs between all going into 5.2-6.5. Kept only when the sutta's segments then
    hold more of their own ms words (bag of words, +10 and +5%): book-wide the expansion makes words that were unique
    anchors repeat, and a sutta that read right before can read worse (PTS an10.21, mn136). -> suttas realigned"""
    spans = {}
    for i, si in enumerate(assign):
        s = sutta_of(body[si][0])
        lo, hi = spans.get(s, (i, i))
        spans[s] = (min(lo, i), max(hi, i + 1))
    segs_of = collections.defaultdict(list)
    for si, (k, _) in enumerate(body):
        segs_of[sutta_of(k)].append(si)
    msc = {}

    def fit(a, lo, hi, ix):
        got = collections.defaultdict(collections.Counter)
        for i in range(lo, hi):
            if toks[i].norm:
                got[a[i]][toks[i].norm] += 1
        n = 0
        for si in ix:
            if si not in msc:
                msc[si] = collections.Counter(norm(w) for w in body[si][1].split() if norm(w))
            n += sum((got[si] & msc[si]).values())
        return n
    done = 0
    for s, (lo, hi) in spans.items():
        ix = segs_of[s]
        if not any('pe…' in body[si][1] for si in ix):
            continue
        if any(sutta_of(body[assign[i]][0]) != s for i in range(lo, hi)):
            continue  # not one contiguous run of words
        sub, _, sm = align(toks[lo:hi], [body[si] for si in ix],
                           {0: before[ix[0]]} if before and ix[0] in before else {}, with_matched=True, pe=True)
        new_assign = list(assign)
        for k, x in enumerate(sub):
            new_assign[lo + k] = ix[x]
        old, new = fit(assign, lo, hi, ix), fit(new_assign, lo, hi, ix)
        heads = lambda a: {a[i] for i in range(lo, hi) if toks[i].norm and is_subhead(body[a[i]][0])}
        if new >= old + max(10, old * 0.05) and heads(new_assign) <= heads(assign):  # no text into an ms heading (BJT patthana1.10:364.0.1)
            assign[lo:hi] = new_assign[lo:hi]
            matched -= set(range(lo, hi))
            matched |= {lo + k for k in sm}
            done += 1
    return done


def realign_dp(toks, body, assign):
    """A sutta repeating one formula with only a name changed (PTS sn55.6 `Yadā mayam bhante Bhagavantaṃ suṇāma
    Kosalehi Malle cārikam pakkamissatī ti …` for Sāvatthī, Kosala, Malla, Vajjī, Kāsi, Magadha), where the edition
    shortens some repeats, can be pulled a block off: sn55.6 5.3 held 4.6-5.3 and 4.6, 5.1 stayed empty. A sutta with
    an empty ms text segment and a segment holding much more than its ms text (more than 1.5 times its words, +5)
    is cut again as a whole: its words, in their order, into its segments in theirs, each segment's piece scored by
    its words found in the segment's ms text (one point) less half a point for each word too many or too few; the best
    cut over the whole sutta wins (dynamic programming). Kept only when the segments then hold more of their own ms
    words (+5 and +3%), fewer ms text segments are left empty, and no word goes into an ms heading it did not hold.
    -> suttas realigned"""
    spans = {}
    for i, si in enumerate(assign):
        s = sutta_of(body[si][0])
        lo, hi = spans.get(s, (i, i))
        spans[s] = (min(lo, i), max(hi, i + 1))
    segs_of = collections.defaultdict(list)
    for si, (k, _) in enumerate(body):
        segs_of[sutta_of(k)].append(si)
    msw = {}

    def ms(si):
        if si not in msw:
            msw[si] = [norm(w) for w in body[si][1].split() if norm(w)]
        return msw[si]
    bagw = {}

    def bag(si):  # a quote closed on `ti` counts both ways: ms `bhavissatī’ti`, PTS `bhavissatī ti` (sn55.6:13.3)
        if si not in bagw:
            bagw[si] = []
            for w in body[si][1].split():
                parts = [norm(p) for p in re.split(r'[’”]', w) if norm(p)]
                bagw[si] += parts + [norm(w)] if len(parts) > 1 else [norm(w)] if norm(w) else []
        return bagw[si]

    def fit(a, lo, hi, u=None, words=ms):  # words standing in their segment that its ms text has (bag of words)
        got = collections.defaultdict(collections.Counter)
        for i in range(lo, hi):
            if toks[i].norm and (u is None or sutta_of(body[a[i]][0]) == u):
                got[a[i]][toks[i].norm] += 1
        return sum(sum((c & collections.Counter(words(si))).values()) for si, c in got.items())
    done = 0
    order = sorted(spans, key=lambda s: spans[s][0])
    for n0, s in enumerate(order):
        unit = order[max(0, n0 - 1):n0 + 2]  # with the suttas before and after: the shift can cross into the next
        # (PTS, BJT, Siam Rath an2.112 print its two cases the other way round, and 1.3 held an2.113:1.1-1.3)
        lo, hi = min(spans[u][0] for u in unit), max(spans[u][1] for u in unit)
        ix = [si for u in unit for si in segs_of[u]]
        if ix != sorted(ix) or any(sutta_of(body[assign[i]][0]) not in unit for i in range(lo, hi)):
            continue  # not one contiguous run of words
        got = collections.Counter(assign[i] for i in range(lo, hi) if toks[i].norm)
        text = [si for si in ix if len(ms(si)) >= 2 and not is_subhead(body[si][0])]
        bare = lambda g, si: g[si] <= (1 if len(ms(si)) >= 4 else 0)  # empty, or one word left of four or more
        # (PTS sn54.11:2.6 held only `ti`, 2.5 its text)
        if not any(bare(got, si) for si in text) or not any(got[si] > 1.2 * len(ms(si)) + 4 for si in ix):
            continue
        tset = set(text)
        trouble = [p for p, si in enumerate(ix) if (si in tset and bare(got, si)) or got[si] > 1.2 * len(ms(si)) + 4]
        clusters = [[trouble[0]]]  # the stretches around them, apart where they are far apart (PTS dn23 is long)
        for p in trouble[1:]:
            if p - clusters[-1][-1] > 20:
                clusters.append([p])
            else:
                clusters[-1].append(p)
        ix0, lo0, hi0, text0 = ix, lo, hi, text
        if len(ix0) <= 400:
            clusters = [[10, len(ix0) - 11]]  # a short group is cut again whole
        for cl in clusters:
            ix, lo, hi = ix0[max(0, cl[0] - 10):cl[-1] + 11], lo0, hi0
            got = collections.Counter(assign[i] for i in range(lo, hi) if toks[i].norm)
            if len(ix) > 400:
                continue
            win = set(ix)
            inwin = [i for i in range(lo, hi) if assign[i] in win]
            if not inwin:
                continue
            lo, hi = inwin[0], inwin[-1] + 1
            if any(assign[i] not in win for i in range(lo, hi)):
                continue
            text = [si for si in text0 if si in win]
            T = [i for i in range(lo, hi) if toks[i].norm]
            if len(T) > 4000:
                continue
            w = [toks[i].norm for i in T]
            was = [assign[i] for i in T]
            n, S, NEG = len(T), len(ix), float('-inf')

            def dp(alpha):
                # f[e][a]: the best score of the segments so far with a words placed, the last segment empty (e=0) or not
                # (e=1). Besides the words in their segment, ties go to fewer runs of empty segments between filled ones
                # (-0.3 each) and fewer filled segments (-0.1 each): an edition prints the first of a repeat and abridges
                # the rest, and the formula's words are the same in every repeat (PTS sn55.6 `Āsanne no Bhagavā ti` in 9.6,
                # not 10.3; `Kāsīhi Vajjī || pe` whole in 10.2; `17. Yadā pana bhante Bhagavantaṃ suṇāma` in 13.1 next to
                # 13.2, not in 12.4)
                f = [[NEG] * (n + 1), [NEG] * (n + 1)]
                f[1][0] = 0
                backs = []
                for j, si in enumerate(ix):
                    want = collections.Counter(bag(si))
                    m = len(bag(si))
                    first = bag(si)[0] if m else None
                    L = 3 * m + 15
                    g = [[NEG] * (n + 1), [NEG] * (n + 1)]
                    bk = [[None] * (n + 1), [None] * (n + 1)]
                    # cuts far behind the best so far are not followed (speed); a cut is weighed less the words it has
                    # placed (alpha 1: each worth up to 1), so that one leaving words for later segments (PTS sn55.6 kept `Kosalehi
                    # Sāvatthiṃ …` for 13.2 past the abridged 10.2-12.6) is not cut off by one that placed them early
                    top = max(v - alpha * a for e in (0, 1) for a, v in enumerate(f[e])) - 12
                    for e in (0, 1):
                        fe = f[e]
                        for a in range(n + 1):
                            if fe[a] - alpha * a < top:
                                continue
                            v = fe[a] - 0.5 * m - (0.3 if e else 0)
                            if v > g[0][a]:
                                g[0][a], bk[0][a] = v, (e, a)
                            have = collections.Counter()
                            ov = kept = 0
                            # opening on its ms text's first word: the formula's words are the same in every repeat, its
                            # first ones are not (PTS sn55.6 13.2 `Kosalehi Sāvatthiṃ cārikam …`)
                            base = fe[a] - 0.1 + (0.5 if a < n and w[a] == first else 0)
                            for b in range(a + 1, min(n, a + L) + 1):
                                x = w[b - 1]
                                if have[x] < want[x]:
                                    ov += 1
                                have[x] += 1
                                kept += was[b - 1] == si
                                v = base + ov - 0.5 * ((b - a) - ov) - 0.5 * (m - ov) + 0.01 * kept  # a tie keeps the old cut
                                if v > g[1][b]:
                                    g[1][b], bk[1][b] = v, (e, a)
                    f = g
                    backs.append(bk)
                if max(f[0][n], f[1][n]) == NEG:
                    return NEG, None
                e = 0 if f[0][n] > f[1][n] else 1
                best = f[e][n]
                cut, b = [0] * S, n
                for j in range(S - 1, -1, -1):
                    e, a = backs[j][e][b]
                    cut[j] = (a, b)
                    b = a
                return best, cut

            def dp5():  # the first way (24.12): words in their segment only, ms words as printed
                f = [[NEG] * (n + 1) for _ in range(S + 1)]
                back = [[0] * (n + 1) for _ in range(S + 1)]
                f[0][0] = 0
                for j, si in enumerate(ix):
                    want = collections.Counter(ms(si))
                    m = len(ms(si))
                    L = 3 * m + 15
                    fj, fn, bn = f[j], f[j + 1], back[j + 1]
                    top = max(fj) - 12
                    for a in range(n + 1):
                        if fj[a] < top:
                            continue
                        have = collections.Counter()
                        ov = kept = 0
                        for b in range(a, min(n, a + L) + 1):
                            if b > a:
                                x = w[b - 1]
                                if have[x] < want[x]:
                                    ov += 1
                                have[x] += 1
                                kept += was[b - 1] == si
                            sc = fj[a] + ov - 0.5 * ((b - a) - ov) - 0.5 * (m - ov) + 0.01 * kept
                            if sc > fn[b]:
                                fn[b], bn[b] = sc, a
                if f[S][n] == NEG:
                    return NEG, None
                cut, b = [0] * S, n
                for j in range(S, 0, -1):
                    a = back[j][b]
                    cut[j - 1] = (a, b)
                    b = a
                return f[S][n], cut

            def apply(cut):
                na = list(assign)
                for j, (a, b) in enumerate(cut):
                    for k in range(a, b):
                        na[T[k]] = ix[j]
                last = na[T[0]]
                for i in range(lo, hi):  # words with no letters go with the word before
                    if toks[i].norm:
                        last = na[i]
                    else:
                        na[i] = last
                for i in range(hi - 2, lo - 1, -1):  # a word broken at a line end goes with its end (PTS mn60 `na- tthi`),
                    # not one closing a quote with a dash (BJT cnd18:33.3 `upapajjissatī’ti-`)
                    if toks[i].norm and re.search(r'[^\W\d_]-$', toks[i].text) and not re.search(r'[’”\'"]', toks[i].text):
                        na[i] = na[i + 1]
                return na
            # three cuts, the one whose segments hold most of their own ms words kept, the first way on a tie (it
            # keeps PTS dn23 `n' atthi …` 11.22-11.25 apart from `atthi …` 11.27-11.32, one bag of words): weighing
            # placed words keeps a cut that leaves them for later (sn55.6 13.2 `Kosalehi Sāvatthiṃ`), not weighing them
            # one that places a long text of no ms words early (PTS mn60 14.6)
            cands = [apply(c) for _, c in (dp5(), dp(0), dp(1)) if c is not None]
            if not cands:
                continue
            old = fit(assign, lo, hi)
            empty = lambda g: sum(1 for si in text if bare(g, si))
            heads = lambda a: {a[i] for i in range(lo, hi) if toks[i].norm and is_subhead(body[a[i]][0])}

            def ok(na):
                if any(na[i] > na[i + 1] for i in range(max(0, lo - 1), min(len(assign) - 1, hi))):
                    return False  # out of order with the words around it (a Paṭṭhāna sutta in two places)
                if any(fit(na, lo, hi, u) < fit(assign, lo, hi, u) for u in unit):
                    return False  # no sutta of the three may fit its ms text less (PTS sn17.26 lost to its neighbour)
                g2 = collections.Counter(na[i] for i in range(lo, hi) if toks[i].norm)
                return fit(na, lo, hi) >= old + max(5, old * 0.03) and empty(g2) < empty(got) and heads(na) <= heads(assign)
            # of the cuts that pass, the one whose segments hold most of their ms words (PTS dn28: the first way put a
            # word in the heading 7.0, the second did not)
            cands = [na for na in cands if ok(na)]
            if cands:
                new_assign = max(cands, key=lambda na: (fit(na, lo, hi), fit(na, lo, hi, words=bag)))
                assign[lo:hi] = new_assign[lo:hi]
                done += 1
    return done


def realign_window(toks, body, assign, width=30):
    """A block repeated almost word for word, one right after the other, can pull the alignment one block back:
    Siam Rath dn29 prints `Taṁ kissa hetu? Evañhetaṁ, cunda, hoti durakkhāte …` (ms 4.12-5.9) and then the same
    words again (5.10-6.1); its first block all went into 4.12 and its second into 4.13-5.1, with 5.2-5.10 empty.
    The sutta aligned on its own (realign_glued) gives the same. Here a segment that holds much more than its ms
    text (more than twice its ms words, +8) with an empty ms text segment among the next 15 (or, if none, among the
    15 before it: BJT mn97 18.6 held 18.1-18.4, the window then starts at the filled segment before them) is in a
    window of `width` segments, whose words are matched with ms word for word (runs of 2 or more): a matched word
    goes to the segment of its ms word, the words between two matched ones are cut between the segments of the ms
    words between them where their letters read most like those (unless there is far more edition text than ms
    there: then it stays whole with the word before). The window
    takes the new assignment only when the number of matched words that stand in their own segment grows by 5 or
    more, also counted over the whole sutta aligned at once (as check_segments.py counts: a repeated passage can
    fool the window, iti81 PTS), fewer ms text segments are left empty (the window must fill what the shift left
    empty: PTS iti81 repeats a paragraph inside 5.1 and BJT sn12.35 7.2 holds a longer text than ms, with nothing
    empty to fill), no segment gets words of which none matches its ms text, and a segment it fills matches at least
    half its ms words (PTS sn12.51: `vedanaṃ vedayati` repeats in 10.1-10.6), and no segment reads less like its ms
    text than before (PTS dn19, Thai Vinaya kd9). -> number of windows realigned"""
    got = collections.Counter(a for i, a in enumerate(assign) if toks[i].norm)
    msw = [[norm(w) for w in t.split() if norm(w)] for _, t in body]
    home_of = {}  # sutta -> {token: the segment of the ms word it matches, the sutta aligned whole}

    def home(s):
        if s not in home_of:
            segs = [j for j, (k, _) in enumerate(body) if sutta_of(k) == s]
            ti = [i for i, a in enumerate(assign) if toks[i].norm and sutta_of(body[a][0]) == s]
            SA = [(w, j) for j in segs for w in msw[j]]
            sm2 = difflib.SequenceMatcher(None, [w for w, _ in SA], [toks[i].norm for i in ti], autojunk=False)
            home_of[s] = {ti[m.b + d]: SA[m.a + d][1] for m in sm2.get_matching_blocks() if m.size >= 2
                          for d in range(m.size)}
        return home_of[s]
    done, si = 0, 0
    while si < len(body):
        s = sutta_of(body[si][0])
        swollen = got[si] > 2 * len(msw[si]) + 8
        ahead = any(msw[j] and not got[j] for j in range(si + 1, min(len(body), si + 16)))
        back = [j for j in range(max(0, si - 15), si) if msw[j] and not got[j] and sutta_of(body[j][0]) == s]
        if not (swollen and (ahead or back)):
            si += 1
            continue
        start = si
        if not ahead:  # the empty segments stand before it (BJT mn97 18.6 holds 18.1-18.4): start at the filled one before them
            start = back[0] - 1
            while start >= 0 and not got[start] and sutta_of(body[start][0]) == s:
                start -= 1
            if start < 0 or sutta_of(body[start][0]) != s:
                si += 1
                continue
        ix = [j for j in range(start, min(len(body), si + width)) if sutta_of(body[j][0]) == s]
        lo = next((i for i, a in enumerate(assign) if a == start), None)
        hi = max((i for i, a in enumerate(assign) if a in ix), default=None)
        if lo is None or hi is None or any(not (ix[0] <= assign[i] <= ix[-1]) for i in range(lo, hi + 1)):
            si += 1
            continue
        hi += 1
        A = [(w, j) for j in ix for w in msw[j]]  # ms words of the window and their segments
        B = [i for i in range(lo, hi) if toks[i].norm]
        sm = difflib.SequenceMatcher(None, [w for w, _ in A], [toks[i].norm for i in B], autojunk=False)
        pairs = [(m.a + d, m.b + d) for m in sm.get_matching_blocks() if m.size >= 2 for d in range(m.size)]
        if not pairs:
            si += 1
            continue
        new = {}
        for a, b in pairs:
            new[B[b]] = A[a][1]
        # the words between two matched ones: cut between the segments of the ms words between them
        for (a1, b1), (a2, b2) in zip([(-1, -1)] + pairs, pairs + [(len(A), len(B))]):
            run = range(b1 + 1, b2)
            if not run:
                continue
            gap = [g for g in range(a1 + 1, a2) if not is_subhead(body[A[g][1]][0]) or a2 - a1 - 1 == 1]
            # a heading's ms words are left out when others stand there: its edition word went to it (Siam Rath dn29
            # 9.10's last word `hotīti` into the heading 10.0)
            if len(run) > 2 * len(gap) + 4:
                gap = []  # much more edition text than ms has here: it stays whole with the word before
            if not gap:
                for b in run:
                    new[B[b]] = A[a1][1] if a1 >= 0 else A[0][1]
                continue
            groups = []  # the gap's ms words by segment
            for g in gap:
                if groups and groups[-1][0] == A[g][1]:
                    groups[-1][1].append(A[g][0])
                else:
                    groups.append((A[g][1], [A[g][0]]))
            ws = [toks[B[b]].norm for b in run]
            if len(groups) == 1:
                cuts = [len(ws)]
            elif len(groups) <= 3 and len(ws) <= 60:  # where the run is cut between segments: by its letters
                # (Thai ud5.5 `… papāto yaṃ | bhikkhave mahāsamuddo`: `yaṃ` is ms 10.2's `Yampi`)
                score = lambda cs: sum(difflib.SequenceMatcher(None, ''.join(ws[x:y]), ''.join(g[1]),
                                                               autojunk=False).ratio()
                                       for (x, y), g in zip(zip((0,) + cs, cs + (len(ws),)), groups))
                cuts = list(max(itertools.combinations(range(len(ws) + 1), len(groups) - 1),
                                key=lambda cs: (score(cs), cs))) + [len(ws)]
            else:
                cuts = [len(ws) * (n + 1) // len(groups) for n in range(len(groups))]
            x = 0
            for (seg, _), y in zip(groups, cuts):
                for b in run[x:y]:
                    new[B[b]] = seg
                x = y
        old_ok = sum(1 for a, b in pairs if assign[B[b]] == A[a][1])
        new_ok = len(pairs)
        cand = list(assign)
        last = ix[0]
        for i in range(lo, hi):
            if i in new:
                last = new[i]
            cand[i] = new.get(i, last)  # words with no letters go with the word before
        if any(cand[i] > cand[i + 1] for i in range(lo, hi - 1)):
            si += 1
            continue  # not in order
        anchored = {A[a][1] for a, _ in pairs}
        had = {assign[i] for i in range(lo, hi) if toks[i].norm}
        if any(toks[i].norm and cand[i] not in anchored and cand[i] not in had for i in range(lo, hi)):
            si += 1
            continue  # a segment would get words without one of them matching its ms text
        hits = collections.Counter(A[a][1] for a, _ in pairs)
        # or its letters read as its ms text: Siam Rath dn29:5.8 `addhāyasmā ñāyapaṭipanno ñāyaṃ ārādhessatīti`, ms
        # `addhāyasmā ñāyappaṭipanno ñāyamārādhessatī’ti` matches one word of three
        letters = lambda j: difflib.SequenceMatcher(None, ''.join(toks[i].norm for i in range(lo, hi) if cand[i] == j),
                                                    ''.join(msw[j]), autojunk=False).ratio()
        if any(hits[j] < max(2, len(msw[j]) / 2) and letters(j) < 0.8
               for j in {cand[i] for i in range(lo, hi) if toks[i].norm} - had):
            si += 1
            continue  # a segment it fills must match at least half its ms words: a repeated formula can fool the
            # window (PTS sn12.51 10.2 got `sukhaṃ ce vedanaṃ vedayati visaññutto taṃ`, the words of 10.4)
        empty = lambda a: sum(1 for j in ix if msw[j] and not is_subhead(body[j][0])
                              and not any(a[i] == j and toks[i].norm for i in range(lo, hi)))
        def like(a, j):  # how much the words a gives segment j read like its ms text
            w = [toks[i].norm for i in range(lo, hi) if a[i] == j and toks[i].norm]
            return difflib.SequenceMatcher(None, w, msw[j], autojunk=False).ratio() if w or msw[j] else 1
        def like_l(a, j):  # the same by letters: Siam Rath dn29:4.13 `evañhetaṃ`, ms `Evaṁ hetaṁ`
            w = ''.join(toks[i].norm for i in range(lo, hi) if a[i] == j and toks[i].norm)
            return difflib.SequenceMatcher(None, w, ''.join(msw[j]), autojunk=False).ratio() if w or msw[j] else 1
        if any(like(cand, j) < like(assign, j) - 0.1 and like_l(cand, j) < like_l(assign, j) - 0.1 for j in ix):
            si += 1
            continue  # no segment may read less like its ms text than before (PTS dn19 prints paragraphs in another
            # order: the window cut them into pieces)
        h = home(s)  # the gain counted as check_segments.py counts it: over the whole sutta, not the window alone
        gain = sum((cand[i] == h[i]) - (assign[i] == h[i]) for i in range(lo, hi) if i in h)
        if new_ok - old_ok >= 5 and gain >= 5 and empty(cand) < empty(assign):
            assign[lo:hi] = cand[lo:hi]
            got = collections.Counter(a for i, a in enumerate(assign) if toks[i].norm)
            done += 1
            si += 1  # the same window again from the next segment: what it moved can swell one further on (Siam Rath dn29:7.5)
        else:
            si += 1
    return done


def rule_starts(toks, body, segs_all, assign):
    """Pātimokkha: a rule the edition numbers (`15.`) begins the ms segment after the rule's title (N.0). When its
    first words read too unlike ms to anchor (Thai `nisīdanasanthatampana bhikkhanā kārayamāmena purāṇasentassa`),
    the alignment leaves them at the end of the rule before (pm 47.2, 114.2): they go on to the rule's own segment."""
    title = lambda k: '-pm:' in k and re.search(r':\d+\.0(\.\d+)?$', k)
    for i, t in enumerate(toks):
        si = assign[i]
        if not t.para or i == 0 or assign[i - 1] != si or title(body[si][0]):
            continue
        to = si + 1
        while to < len(body) and title(body[to][0]):
            to += 1
        if to == si + 1 or to >= len(body):
            continue
        j = i
        while j < len(toks) and assign[j] == si:
            assign[j] = to
            j += 1
    # an end line the alignment spread over segments ms has and the edition not (Thai `nidānuddeso niṭṭhito.` over
    # pm 7.1-7.4, the questions after the nidāna Thai does not print) goes whole to ms's end line just after
    i = 0
    while i < len(toks):
        j = i
        while j < len(toks) and toks[j].entry == toks[i].entry:
            j += 1
        segs = sorted(set(assign[i:j]))
        if toks[i].end and len(segs) > 1 and '-pm:' in body[segs[0]][0]:
            got = set(assign)
            to = next((s for s in range(segs[-1] + 1, min(len(body), segs[0] + 8))
                       if colophon(body[s][1]) and s not in got), None)
            if to is not None:
                assign[i:j] = [to] * (j - i)
        i = j


def danda_split(toks, body, assign):
    """A half-verse or an end line the edition marks off with `||` in the segment before an empty one: PTS sn14.29
    3.5 `Chaṭṭham Aṭṭhaṅgiko vutto || Dasaṅgena ca sattamam`, ms 3.5 `Chaṭṭhaṁ aṭṭhaṅgiko vutto,` and 3.6 `dasaṅgena ca
    sattamaṁ.` with 3.6 empty; PTS sn12.20 5.10 `Dasamaṃ || || Āhāravaggo dutiyo`, ms 5.11 `Āhāravaggo dutiyo.`. When the
    words after a `||` (all of them, or those up to the next `||`) read as the next ms segment (0.8 or more) and that
    segment got nothing, they go to it; again for
    the one after it (the four lines of an uddāna in one segment, sn49.1-12). The words before must not read less like
    their own ms text. -> number of moves"""
    msw = [[norm(w) for w in t.split() if norm(w)] for _, t in body]
    ratio = lambda a, b: difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() if a or b else 1
    moves, changed = 0, True
    while changed:
        changed = False
        got = collections.defaultdict(list)
        for i, a in enumerate(assign):
            got[a].append(i)
        for si in sorted(got):
            sj = si + 1
            if sj >= len(body) or not msw[sj] or sutta_of(body[sj][0]) != sutta_of(body[si][0]) \
                    or any(toks[i].norm for i in got.get(sj, ())):  # nothing but punctuation counts as empty
                continue
            ix = got[si]
            if got.get(sj) and min(got[sj]) < max(ix):
                continue
            cuts = [n for n, i in enumerate(ix) if '|' in toks[i].text and n + 1 < len(ix)]
            whole = [toks[i].norm for i in ix if toks[i].norm]
            for c, n in enumerate(cuts):
                head = [toks[i].norm for i in ix[:n + 1] if toks[i].norm]
                tail = [toks[i].norm for i in ix[n + 1:] if toks[i].norm]
                nxt = cuts[c + 1] if c + 1 < len(cuts) else len(ix)  # the piece up to the next `||`
                piece = [toks[i].norm for i in ix[n + 1:nxt + 1] if toks[i].norm]
                if piece and head and max(ratio(tail, msw[sj]), ratio(piece, msw[sj])) >= 0.8 \
                        and ratio(head, msw[si]) >= ratio(whole, msw[si]):
                    for i in ix[n + 1:]:
                        assign[i] = sj
                    moves += 1
                    changed = True
                    break
            if changed:
                break
    return moves


def quote_ti_back(toks, body, assign):
    """The closing `ti` of a quotation that PTS prints as a word of its own, put at the start of the next segment:
    PTS an1.5 `… cittaṃ pariyādāya tiṭṭhati ti. 6.`, ms 1.2 `… tiṭṭhatī”ti.` and 1.3 `Pañcamaṁ.` got `ti`; sn34.50
    1.8 `ti || || (51)`. When the first word of a segment is `ti`, its own ms text does not start with ti / iti, and
    the ms text of the segment before (the same sutta) ends a quotation there (`…”ti`, or its last word is the
    edition's word before with ti), the `ti` goes back to that one.
    -> number of moves"""
    msw = [[norm(w) for w in t.split() if norm(w)] for _, t in body]
    first = {}
    for i, a in enumerate(assign):
        if toks[i].norm and a not in first:
            first[a] = i
    moves = 0
    for si, i in first.items():
        if toks[i].norm != 'ti' or not msw[si] or msw[si][0] in ('ti', 'iti'):
            continue
        sj = si - 1
        while sj >= 0 and not msw[sj] and sutta_of(body[sj][0]) == sutta_of(body[si][0]):
            sj -= 1
        if sj < 0 or sutta_of(body[sj][0]) != sutta_of(body[si][0]) \
                or not any(assign[x] == sj for x in range(max(0, i - 40), i)):
            continue
        last = body[sj][1].split()[-1] if body[sj][1].split() else ''
        prev = next((toks[x].norm for x in range(i - 1, max(-1, i - 40), -1) if toks[x].norm), '')
        if not (re.search(r'[”’"\']ti\W*$', last) or (prev and prev + 'ti' == msw[sj][-1])):
            continue  # a quotation that ends there (an10.199-210 `sappatisso hoti …` is none)
        assign[i] = sj
        x = i + 1  # the danda after it goes with it (`ti || ||`); a number (`ti. 6.`) stays
        while x < len(toks) and assign[x] == si and not toks[x].norm and re.fullmatch(r'[|.,;:]+', toks[x].text):
            assign[x] = sj
            x += 1
        moves += 1
    return moves


NITTHIT = norm('niṭṭhita')[:-1]
HEAD_KEY = re.compile(r'\.0(\.\d+)?$')  # an ms heading segment: dn16:1.4.0, ds2.3.2:108.0.1


def tail_split(toks, body, assign):
    """The words of an empty segment left at the end of the segment before, with no `||` to cut at (danda_split):
    PTS snp4.12 4.3 `na tesaṃ koci parihīnapañño, diṭṭhi hi tesam pi tathā samattā`, ms 4.3 `Na tesaṁ koci
    parihīnapañño,` and 4.4 `Diṭṭhī hi tesampi tathā samattā.` with 4.4 empty; PTS dn22:22.11 held 22.12 and 22.13.
    When the next segment (or the next two) has ms text and no edition words, the end of this one that reads as
    that ms text goes to it: letters compared, so `tesam pi` is `tesampi` (0.8 or more), cut at a word; the words
    left must not read less like their own ms text. -> number of moves"""
    msw = [[norm(w) for w in t.split() if norm(w)] for _, t in body]
    lr = lambda a, b: difflib.SequenceMatcher(None, ''.join(a), ''.join(b), autojunk=False).ratio() if a or b else 1
    got = collections.defaultdict(list)
    for i, a in enumerate(assign):
        got[a].append(i)
    empty = lambda s: s < len(body) and msw[s] and not any(toks[i].norm for i in got.get(s, ()))
    moves = 0
    for si in sorted(got):
        sj = si + 1
        if not msw[si] or not empty(sj) or sutta_of(body[sj][0]) != sutta_of(body[si][0]):
            continue
        ix = got[si]
        if got.get(sj) and min(got[sj]) < max(ix):
            continue
        words = [n for n, i in enumerate(ix) if toks[i].norm]
        w = [toks[ix[n]].norm for n in words]
        if len(w) > 80:  # the cut search is cubic; a block this long (Paṭṭhāna) is not a held tail
            continue
        depth, open_at = 0, []  # open_at[n]: word n stands inside [ ] (a BJT/PTS bracketed title), no cut before it
        for n, i in enumerate(ix):
            if toks[i].norm:
                open_at.append(depth > 0 and not toks[i].text.startswith('['))
            depth += toks[i].text.count('[') - toks[i].text.count(']')
        ends = [n for n, x in enumerate(w) if x.startswith(NITTHIT)]  # '… kathā niṭṭhitā' closes the section before
        head = HEAD_KEY.search(body[sj][0])
        prev_heads = [msw[x] for x in range(si, -1, -1) if HEAD_KEY.search(body[x][0]) and msw[x]
                      and sutta_of(body[x][0]) == sutta_of(body[si][0])][:12] if head else []
        nxt = msw[sj + 1] if head and sj + 1 < len(body) else []
        own = lr(w, msw[si])
        two = empty(sj + 1) and sutta_of(body[sj + 1][0]) == sutta_of(body[si][0])
        best = None
        for c in range(1, len(w)):
            if open_at[c] or lr(w[:c], msw[si]) < own:
                continue
            for e in range(c + 1, len(w) + 1):
                if e < len(w) and open_at[e]:
                    continue
                if head and any(c <= n < e for n in ends):  # VRI kd9 7.14.32: the end-title is not the next heading
                    continue
                r = lr(w[c:e], msw[sj])
                if r < 0.8:
                    continue
                if e < len(w) and not (two and lr(w[e:], msw[sj + 1]) >= 0.8):
                    continue
                if best is None or r > best[0]:
                    best = (r, c, e)
        # into a heading only its title: not the start of the text under it (Thai ds1.2 41.0 `sañañojaniyā`,
        # BJT patthana2.1 465.0 `(sahajātavāropi`), not the end-label of a section before (BJT ds2.3.2 125.0
        # `ganthagocchakaṃ`, BJT Yamaka `(anuloma okāsa)` closes 'Anulomaokāsa', not 'Anulomapuggalokāsa')
        if best and head:  # checked on the best cut only: when it is refused, a worse cut is no title either
            r, c, e = best
            if nxt and lr(w[c:e], nxt[:e - c]) > r or any(lr(w[c:e], h) > r for h in prev_heads):
                best = None
        if best:
            _, c, e = best
            for n in range(words[c], len(ix)):
                assign[ix[n]] = sj if e == len(w) or n < words[e] else sj + 1
            moves += 1
    return moves


def tail_shift(toks, body, assign):
    """The end of a segment that belongs at the start of the next one, which holds words of its own (tail_split
    takes only an empty next one): PTS and Siam Rath ud4.1:2.2 end in `upasaṅkamitvā kimikāḷāya nadiyā tīre
    jaṅghāvihāraṃ anucaṅkamamāno anuvicaramāno`, ms 2.2 ends at `tenupasaṅkami.` and 2.3 holds those words (the
    editions put `addasā kho` after them). A cut at a word moves the end when both segments then read more like their
    own ms text (letters compared, each by 0.05 or more). -> number of moves"""
    msw = [[norm(w) for w in t.split() if norm(w)] for _, t in body]
    lr = lambda a, b: difflib.SequenceMatcher(None, ''.join(a), ''.join(b), autojunk=False).ratio() if a or b else 1
    got = collections.defaultdict(list)
    for i, a in enumerate(assign):
        got[a].append(i)
    moves = 0
    for si in sorted(got):
        sj = si + 1
        if not msw[si] or sj >= len(body) or not msw[sj] or sutta_of(body[sj][0]) != sutta_of(body[si][0]):
            continue
        if any(HEAD_KEY.search(body[x][0]) or is_subhead(body[x][0]) for x in (si, sj)):
            continue  # not into or out of a heading (MSO dn34:1.3.0 `Dve dhammā` took the next text's words)
        ix, jx = got[si], got.get(sj, [])
        words = [n for n, i in enumerate(ix) if toks[i].norm]
        w = [toks[ix[n]].norm for n in words]
        v = [toks[i].norm for i in jx if toks[i].norm]
        if not v or len(w) < 2 or len(w) > 80 or min(jx) < max(ix):
            continue
        if 'pe' in msw[si] or 'pe' in msw[sj] or 'pe' in w or 'pe' in v:
            continue  # an abbreviated text reads unlike the full one (BJT/PTS mn53:18.3 `…pe… dutiyaṁ jhānaṁ`)
        own_i, own_j = lr(w, msw[si]), lr(v, msw[sj])
        if own_i >= 0.95:
            continue
        best = None
        for c in range(1, len(w)):
            gi, gj = lr(w[:c], msw[si]) - own_i, lr(w[c:] + v, msw[sj]) - own_j
            if gi >= 0.05 and gj >= 0.05 and (best is None or gi + gj > best[0]):
                best = (gi + gj, c)
        if best:
            for n in range(words[best[1]], len(ix)):
                assign[ix[n]] = sj
            moves += 1
    return moves


END_TITLE = re.compile(r'(vaggo|vagge|samyuttam|pannasako|pannasakam|nipato)$|^(samatt|nitthit)')


def title_of(m):
    """the words of an ms end title that the edition prints too: a few words, one of them …vaggo, …saṁyuttaṁ,
    niṭṭhita-…; or a sutta's name and its ordinal, the ordinal left out (Snp `Āḷavakasuttaṁ dasamaṁ.`, PTS
    `ĀḶAVAKASUTTAṂ NIṬṬHITAṂ.`; `Mogharājamāṇavapucchā pannarasamā.`)"""
    if not 1 <= len(m) <= 5:
        return None
    if any(END_TITLE.search(x) for x in m):
        return m
    if 2 <= len(m) <= 3 and ordinal(m[-1]) and re.search(r'(sutta|suttam|puccha)$', m[-2]):
        return m[:-1]
    return None


def end_title_split(toks, body, assign):
    """A section's end title that the edition prints on the line of the last sentence, with the ordinal line ms
    puts between (`Dasamaṁ.`) not printed: PTS sn22.92 2.6 `… suvimuttan ti || || Theravaggo catuttho || Tatruddānam
    bhavati`, ms 2.7 `Dasamaṁ.`, 2.8 `Theravaggo catuttho.`; an2.31 1.13 `… paññāvimuttī ti. Bālavaggo tatiyo.`
    When a segment up to three ahead is an ms end title (a few words, one of them …vaggo, …saṁyuttaṁ, …paṇṇāsako,
    …nipāto, samatta-, niṭṭhita-) and the edition left it and every segment between empty, the words from where the
    title reads (letters, 0.8 or more) to the end of the line go to it, with what follows the title on that line
    (the edition's uddāna opening, `Sabbam eva Sāvatthinidānaṃ`). The words left must not read less like their own
    ms text, and the title must not be in that ms text. -> number of moves"""
    msw = [[norm(w) for w in t.split() if norm(w)] for _, t in body]
    lr = lambda a, b: difflib.SequenceMatcher(None, ''.join(a), ''.join(b), autojunk=False).ratio() if a or b else 1
    got = collections.defaultdict(list)
    for i, a in enumerate(assign):
        got[a].append(i)
    has = lambda s: any(toks[i].norm for i in got.get(s, ()))
    moves = 0
    for si in sorted(got):
        if not msw[si] or HEAD_KEY.search(body[si][0]):
            continue
        sj = next((s for s in range(si + 1, min(si + 4, len(body)))
                   if sutta_of(body[s][0]) == sutta_of(body[si][0]) and title_of(msw[s])), None)
        if sj is None or any(has(s) for s in range(si + 1, sj + 1)):
            continue
        ix = [i for i in got[si] if toks[i].norm]
        w = [toks[i].norm for i in ix]
        t = title_of(msw[sj])
        if lr(t, msw[si][-len(t):]) >= 0.8:  # ms itself has the title in this line
            continue
        own = lr(w, msw[si])
        for c in range(1, len(w) - len(t) + 1):
            if lr(w[c:c + len(t)], t) >= 0.8 and lr(w[:c], msw[si]) >= own:
                first = got[si].index(ix[c])
                for i in got[si][first:]:
                    assign[i] = sj
                moves += 1
                break
    return moves


def gap_fragments(toks, body, assign):
    """The start of a sentence left before a passage the edition does not print. PTS dn22 has no appiya / piya
    passage (ms 18.27-18.32); the alignment put `Katamañ ca bhikkhave`, the opening of the next question, in 18.27
    and the rest of it, `yam p' icchaṃ na labhati …`, in 18.33. When all a segment got is a short piece (up to 4
    words, no closing stop) that the ms segment after the empty ones begins with, and not the segment's own ms text,
    and that next segment's edition text begins in lower case, the piece goes on to it."""
    def joined(ws):
        return ''.join(norm(w) for w in ws)
    got = collections.defaultdict(list)
    for i, si in enumerate(assign):
        got[si].append(i)
    for si in sorted(got):
        ix = got[si]
        words = [toks[i].text for i in ix]
        if not (0 < len([w for w in words if norm(w)]) <= 4) or re.search(r'[.?!;:’”\'"]\s*$', words[-1]) \
                or ix != list(range(ix[0], ix[-1] + 1)):
            continue
        j = si + 1
        while j < len(body) and j - si <= 12 and not got.get(j):
            j += 1
        if j >= len(body) or j == si + 1 or not got.get(j):
            continue
        if not any(body[k][1].strip() and not re.search(r':\d+\.0(\.\d+)?$', body[k][0]) for k in range(si + 1, j)):
            continue  # no ms text in between: not a passage the edition left out
        nxt = toks[got[j][0]].text.lstrip('‘“"\'(')
        frag = joined(words)
        if not nxt[:1].islower() or len(frag) < 6:  # `na`: too short to tell
            continue
        to = joined(body[j][1].split())
        more = frag + joined(toks[i].text for i in got[j][:3])  # the piece and the words after it read as ms does
        if to.startswith(frag) and not joined(body[si][1].split()).startswith(frag) \
                and difflib.SequenceMatcher(None, more, to[:len(more)]).ratio() >= 0.8:
            for i in ix:
                assign[i] = j
            got[j][:0], got[si] = ix, []


NOTES = None


PEYYALA_ANY = re.compile(r'…\s*(pe|la|pa)\s*…|\bpe\b|-pe-|\.\.\.pe', re.I)


def place(chunk, ms_paths, ed, out_dir, label, report, write_books=None):
    segs_all, keys_all = [], []
    files = []
    for p in ms_paths:
        d = json.load(open(p, encoding='utf-8'))
        files.append((p, list(d.keys())))
        for k, v in d.items():
            keys_all.append(k)
            segs_all.append((k, re.sub(r'</?b>', '', v)))  # ms marks the lemma of niddesa books in <b>
    ms_text = dict(segs_all)
    slots = header_slots(keys_all, ms_text)
    slot_keys = {k for v in slots.values() for k in v}
    body, before, hold = [], {}, []
    for k, v in segs_all:
        if k in slot_keys:
            if k.split(':')[1].startswith('0.'):
                hold.append((sutta_of(k), v))
            continue
        # the title anchors before the first text segment, after ms subheadings that open the sutta
        # (Vinaya pc1:1.0.2 "Ime kho panāyasmanto dvenavuti pācittiyā dhammā…", printed before the title)
        if hold and not (is_subhead(k) and sutta_of(k) == hold[0][0]):
            before[len(body)], hold = [h for _, h in hold], []
        body.append((k, v))
    assign, score = align(chunk.toks, body, before)
    toks = heads_as_text(chunk.toks, assign, body, [v for k, v in segs_all if k in slot_keys])
    if len(toks) != len(chunk.toks):
        chunk.toks = toks
    assign, score, matched = align_book(chunk.toks, body, before)
    realign_glued(chunk.toks, body, before, assign, matched)
    realign_pe(chunk.toks, body, before, assign, matched)
    realign_window(chunk.toks, body, assign)
    realign_dp(chunk.toks, body, assign)
    rule_starts(chunk.toks, body, segs_all, assign)
    gap_fragments(chunk.toks, body, assign)
    danda_split(chunk.toks, body, assign)
    tail_split(chunk.toks, body, assign)
    tail_shift(chunk.toks, body, assign)
    end_title_split(chunk.toks, body, assign)
    quote_ti_back(chunk.toks, body, assign)
    blocks = collections.defaultdict(list)
    for i, t in enumerate(chunk.toks):
        if t.block:
            blocks[t.entry].append(i)
    for ix in blocks.values():
        first = min(assign[i] for i in ix)
        for i in ix:
            assign[i] = first

    text = collections.defaultdict(list)
    refs = collections.defaultdict(list)
    vars_ = collections.defaultdict(list)
    leftover_heads = list(chunk.pending)
    body_words = collections.defaultdict(list)
    body_idx = collections.defaultdict(list)
    def home(h, si):
        """an empty ms segment just before si that this title line is the end line of (same first word)"""
        hw = [norm(x) for x in h.split() if norm(x)]
        if not hw or len(hw) > 6:
            return None
        for j in range(si - 1, max(-1, si - 5), -1):
            k, v = body[j]
            vw = [norm(x) for x in v.split() if norm(x)]
            if vw and vw[0] == hw[0] and not text[k] and not body_words[k]:
                return k
            if body_words[k]:  # stop at edition text already placed
                break
        return None

    seen = set()
    for n_tok, (t, si) in enumerate(zip(chunk.toks, assign)):
        if t.heads:
            keep = []
            for c, h in t.heads:
                k = home(h, si) if not keep else None  # only the leading end lines
                if k:
                    text[k].append(h)
                else:
                    keep.append((c, h))
            t.heads = keep
        key = body[si][0]
        s = sutta_of(key)
        start = s not in seen  # first edition word of this sutta
        seen.add(s)
        if t.heads:
            prev = body[si - 1][0] if si > 0 else None
            if start and slots.get(s):
                put_heads(t.heads, slots[s], text, t.para, ms_text)
            elif prev and sutta_of(prev) == s and is_subhead(prev) and not text[prev]:
                text[prev].append(' '.join(h for _, h in t.heads))  # a subheading ms keeps in its own N.0 segment
            else:
                text[key].append(' '.join(h for _, h in t.heads))
        elif t.para and start:
            sl = [k for k in slots.get(s, []) if not k.split(':')[1].startswith('0.')]
            if sl and not text[sl[0]]:
                text[sl[0]].append(t.para + '.')
        if t.glue and body_words[key] and text[key] and text[key][-1].endswith(body_words[key][-1]):
            text[key][-1] += t.text
        else:
            text[key].append(t.text)
        body_words[key].append(t.text)
        body_idx[key].append(n_tok)
        refs[key].extend(r for r in t.refs if r not in refs[key])
        vars_[key].extend(f'{l} → {r}' for l, r in t.vars)
    # a leading N.0 that ms gives a title (VRI Pātimokkha "Pubbakaraṇaṃ-4" printed as a text line) takes the
    # edition's first words of the sutta when they are that title
    first = {}
    for k, _ in body:
        first.setdefault(sutta_of(k), k)
    for s_, ks in slots.items():
        k0 = next((k for k in ks if not k.split(':')[1].startswith('0.')), None)
        want = [w for w in map(norm, ms_text.get(k0, '').split()) if w] if k0 else []
        f = first.get(s_)
        if want and not text[k0] and f and [re.sub(r'\d+$', '', norm(w)) for w in text[f][:len(want)]] == want:
            n = len(want)
            while n < len(text[f]) and not norm(text[f][n]):  # "-4"
                n += 1
            text[k0], text[f] = text[f][:n], text[f][n:]
    # an ms line "Namo tassa…" opening a sutta (its first segment after 0.x), that the edition prints elsewhere (as a
    # title, Yamaka), takes none of its words: they go on to the next segment; and the other way, the edition's Namo
    # tassa printed in the next segment's title (Siam Rath Paṭṭhāna) comes back to it. Not a Namo tassa said in the
    # text (dn21:2.10.8).
    allk = [k for k, _ in segs_all]
    opening = {}
    for k in allk:
        if not k.split(':')[1].startswith('0.'):
            opening.setdefault(sutta_of(k), k)
    for i, k in enumerate(allk[:-1]):
        if opening.get(sutta_of(k)) != k or not ''.join(map(norm, ms_text.get(k, '').split())).startswith('namotassa'):
            continue
        k2 = allk[i + 1]
        if text[k] and 'namo' not in [norm(w) for w in ' '.join(text[k]).split()[:6]]:
            text[k2][:0], text[k] = text[k], []
        elif not text[k]:
            ws = ' '.join(text[k2]).split()  # a title line is one string of several words
            nxt = [norm(w) for w in ws[:12]]
            if 'namo' in nxt and 'sammasambuddhassa' in nxt[nxt.index('namo'):]:
                n = nxt.index('sammasambuddhassa', nxt.index('namo')) + 1
                text[k], text[k2] = [' '.join(ws[:n])], ([' '.join(ws[n:])] if ws[n:] else [])
    # and the edition's Namo tassa at the end of the book's title line, in a 0.x slot (Siam Rath pj1 `vinayapiṭake
    # mahāvibhaṅgassa paṭhamo bhāgo namo tassa …`, BJT kd11 `vinayapiṭake cullavaggapāḷi namo tassa …`), goes to the
    # empty ms line Namo tassa… among the sutta's first two segments after 0.x (kd11 1.0 is `-`, 1.1.1 Namo tassa)
    firsts = collections.defaultdict(list)
    for k in allk:
        if not k.split(':')[1].startswith('0.'):
            firsts[sutta_of(k)].append(k)
    for s_, ks in firsts.items():
        k = next((x for x in ks[:2] if ''.join(map(norm, ms_text.get(x, '').split())).startswith('namotassa')), None)
        if not k or text[k]:
            continue
        for kk in slots.get(s_, []):
            if not kk.split(':')[1].startswith('0.') or not text[kk]:
                continue
            ws = ' '.join(text[kk]).split()
            nw = [norm(w) for w in ws]
            if 'namo' not in nw or 'sammasambuddhassa' not in nw[nw.index('namo'):]:
                continue
            a = nw.index('namo')
            b = nw.index('sammasambuddhassa', a) + 1
            if any(nw[b:]):
                continue  # words after it: they would come before it
            text[kk], text[k] = ([' '.join(ws[:a])] if ws[:a] else []), [' '.join(ws[a:])]
            break
    # an empty ms heading (0.x, N.0) takes its title, word for word, from the end of the text segment before or the
    # start of the one after, where the edition printed it in the text (VRI vb17 `Ekakaṃ. 2. Dukamātikā (1)`, BJT dt1.2 `abbhantaramātikā.
    # pañcakkhandhā`); and an N.0 heading keeps only its title: the edition's text after it goes on to the next segment
    # (BJT patthana1.2:6.0 `ārammaṇa kusalañca dhammaṃ paṭicca …`)
    def head_key(k):
        sk = k.split(':')[1]
        return sk.startswith('0.') or re.search(r'(^|\.)0(\.\d+)?$', sk)

    def ms_words(k):
        return [w for w in map(norm, ms_text.get(k, '').split()) if w]
    # a chain of headings the edition prints as one line, in one of them (MSO patthana3.1 114.0.5 `Hetuduka,
    # Vedanāttika Sukhāyavedanāyasampayuttapada Paṭiccādivāra Paccayacatukka Hetu`, ms 114.0.1-114.0.5 one heading
    # each): over a run of ms headings of six words or fewer, the words are cut again so that most of them match their
    # own heading; a word that matches none stays with the heading before it. Only when the chain came in one heading
    # with two words or more over its own, more words then match, and no heading loses a word it matched; a
    # `Namo tassa…` line is no heading here, nor 0.1, the name of the book (Siam Rath bv12 `dasamo padumuttara
    # buddhavaṃso` is 0.2 Padumuttarabuddhavaṁsa, not 0.1 Buddhavaṁsa).
    @functools.lru_cache(maxsize=None)
    def alike(x, y):  # x of the edition, y of ms. A spelling apart (Saṃkiliṭṭhattika / Saṅkiliṭṭhattika) is the same
        # word, and so is an edition's word that starts with the ms word (VRI `Hetupaccayo` / Hetu,
        # `Kusalattika-vedanāttikaṃ` / Kusalattika); not the other way (BJT an10.119 `paṭhama paccorohaṇī suttaṃ` is
        # no Paccorohaṇivagga)
        return x == y or difflib.SequenceMatcher(None, x, y, autojunk=False).ratio() >= 0.9 \
            or (len(y) >= 4 and 3 * len(y) >= len(x) and x.startswith(y))

    @functools.lru_cache(maxsize=None)
    def hits(a, b):  # words in order that match
        row = [0] * (len(b) + 1)
        for x in a:
            nrow = [0]
            for n, y in enumerate(b):
                nrow.append(row[n] + 1 if alike(x, y) else max(row[n + 1], nrow[n]))
            row = nrow
        return row[-1]
    i = 0
    while i < len(allk):
        run = []
        while i < len(allk) and head_key(allk[i]) and 0 < len(ms_words(allk[i])) <= 6 and not body_words[allk[i]] \
                and ms_words(allk[i])[:2] != ['namo', 'tassa'] and not allk[i].endswith(':0.1') \
                and (not run or sutta_of(allk[i]) == sutta_of(run[0])):
            run.append(allk[i])
            i += 1
        if not run:
            i += 1
            continue
        ws = ' '.join(h for k in run for h in text[k]).split()
        wn = [n for n, w in enumerate(ws) if norm(w)]
        w = [norm(ws[n]) for n in wn]
        if len(run) < 2 or not w or len(w) > 40:
            continue
        had = [hits(tuple(x for x in map(norm, ' '.join(text[k]).split()) if x), tuple(ms_words(k))) for k in run]
        src = [k for k in run if ' '.join(text[k]).strip()]
        if len(src) != 1 or len(w) < len(ms_words(src[0])) + 2:
            continue  # the chain came in one heading, two words or more over its own
        old = sum(had)
        best = [[None] * (len(w) + 1) for _ in range(len(run) + 1)]  # (matches, starts) for t words in j headings
        best[0][0] = (0, ())
        for j in range(1, len(run) + 1):
            mw = tuple(ms_words(run[j - 1]))
            for t in range(len(w) + 1):
                for u in range(t + 1):
                    if best[j - 1][u] is not None:
                        sc = best[j - 1][u][0] + hits(tuple(w[u:t]), mw)
                        if best[j][t] is None or sc >= best[j][t][0]:  # ties: the later cut
                            best[j][t] = (sc, best[j - 1][u][1] + (u,))
        sc, starts = best[len(run)][len(w)]
        if sc <= old:
            continue
        def cut(u):
            if u >= len(wn):
                return len(ws)
            c = wn[u]
            while c > (wn[u - 1] + 1 if u else 0) and not norm(ws[c - 1]):
                c -= 1
            return c
        starts = list(starts) + [len(w)]
        first = next((j for j in range(len(run)) if hits(tuple(w[starts[j]:starts[j + 1]]), tuple(ms_words(run[j])))), None)
        for j in range(first or 0):  # words before the first match go with it, not into the headings before
            starts[j + 1] = starts[0]
        if any(hits(tuple(w[starts[j]:starts[j + 1]]), tuple(ms_words(k))) < had[j] for j, k in enumerate(run)):
            continue  # no heading loses a word it matched
        bounds = [0] + [cut(u) for u in starts[1:-1]] + [len(ws)]
        for j, k in enumerate(run):  # a number or a mark before a word goes with that word
            piece = ws[bounds[j]:bounds[j + 1]]
            text[k] = [' '.join(piece)] if piece else []
    for i, k in enumerate(allk):
        want = ms_words(k)
        if not head_key(k) or not want or len(want) > 6:
            continue
        prev = allk[i - 1] if i and sutta_of(allk[i - 1]) == sutta_of(k) else None
        nxt = allk[i + 1] if i + 1 < len(allk) and sutta_of(allk[i + 1]) == sutta_of(k) else None
        if text[k] and nxt and not head_key(nxt):
            # ms repeats its heading as the first words of the text (patthana2.1:41 `Hetu` / `Hetu dhammo hetussa …`,
            # dn34:1.2 `Eko dhammo` / `Eko, āvuso, dhammo …`): an edition that printed those words only once, or only
            # the first of them, printed them in the text
            ws = ' '.join(text[k]).split()
            got = [w for w in map(norm, ws) if w]
            if got and got == ms_words(nxt)[:len(got)] and got == want[:len(got)] and \
                    [w for w in map(norm, ' '.join(text[nxt]).split()) if w][:len(got)] != got:
                text[k], text[nxt] = [], [' '.join(ws)] + text[nxt]
                continue
        if not text[k]:
            if prev and text[prev] and not head_key(prev):
                ws = ' '.join(text[prev]).split()
                ix = [j for j, w in enumerate(ws) if norm(w)]
                if len(ix) > len(want) and ms_words(prev)[-len(want):] != want:
                    start = ix[-len(want)]
                    while start > ix[-len(want) - 1] + 1 and not norm(ws[start - 1]):
                        start -= 1  # its number: `2.`
                    if [norm(ws[j]) for j in ix[-len(want):]] == want:  # the whole title, word for word
                        text[prev], text[k] = [' '.join(ws[:start])], [' '.join(ws[start:])]
                        continue
            if nxt and text[nxt] and not head_key(nxt):
                ws = ' '.join(text[nxt]).split()
                ix = [j for j, w in enumerate(ws) if norm(w)]
                if len(ix) > len(want) and ms_words(nxt)[:len(want)] != want:
                    end = ix[len(want) - 1] + 1
                    if [norm(ws[j]) for j in ix[:len(want)]] == want:
                        text[k], text[nxt] = [' '.join(ws[:end])], [' '.join(ws[end:])]
        elif nxt and not k.split(':')[1].startswith('0.'):
            ws = ' '.join(text[k]).split()
            ix = [j for j, w in enumerate(ws) if norm(w)]
            if len(ix) >= len(want) + 4 and [norm(ws[j]) for j in ix[:len(want)]] == want:
                rest = [norm(ws[j]) for j in ix[len(want):len(want) + 6]]
                if sum(w in ms_words(nxt)[:10] for w in rest) >= 0.6 * len(rest):
                    end = ix[len(want) - 1] + 1
                    text[k], text[nxt] = [' '.join(ws[:end])], [' '.join(ws[end:])] + text[nxt]
    # a boundary a few words off: an edition that prints no stop between two ms segments (BJT dn2:70.1 `… balamattā,
    # so aparena samayena …`) can have the start of the next segment at the end of this one, or the end of the one
    # before at its start. Those words go over when the neighbour lacks them and both segments then read closer to ms.
    def ed_words(k):
        return [w for w in map(norm, ' '.join(text[k]).split()) if w]

    def fit(k, ws):
        return difflib.SequenceMatcher(None, ms_words(k), ws, autojunk=False).ratio() if ws else 0.0

    def plain(k):
        return text[k] and not head_key(k) and not PEYYALA_ANY.search(' '.join(text[k]) + ' ' + ms_text.get(k, ''))
    # two words glued by a quote or an elision mark across an ms boundary (BJT dn23:23.48 `evamāha’purato`, mn56:24.2
    # `so’dāni`): split where the halves are the last word of this segment and the first of the next
    for i in range(len(allk) - 1):
        k, nxt = allk[i], allk[i + 1]
        if sutta_of(k) != sutta_of(nxt) or not text[k] or head_key(nxt):
            continue
        ws = ' '.join(text[k]).split()
        m = re.fullmatch(r"(.*[^\W\d_])([’'‘][^\W\d_].*)", ws[-1]) if ws else None
        ma, mb = ms_words(k), ms_words(nxt)
        if m and ma and mb and norm(m.group(1)) == ma[-1] and norm(m.group(2)) == mb[0] and \
                [w for w in map(norm, ' '.join(text[nxt]).split()) if w][:1] != mb[:1]:
            text[k], text[nxt] = [' '.join(ws[:-1] + [m.group(1)])], [m.group(2)] + text[nxt]

    def loose(ws):  # spacing and ṃ/ñ before a consonant aside: `bhattañcassa` is `bhattaṁ cassa`
        return re.sub(r'[mn](?=[^aeiou]|$)', 'n', ''.join(ws))

    def same(xs, ys):  # the words xs are the words ys[:m] for some m: that m, else 0
        lx = loose(xs)
        return next((m for m in range(1, len(ys) + 1) if loose(ys[:m]) == lx), 0)
    for i in range(len(allk) - 1):
        k, nxt = allk[i], allk[i + 1]
        if sutta_of(k) != sutta_of(nxt) or not (plain(k) and plain(nxt)):
            continue
        a, b, ma, mb = ed_words(k), ed_words(nxt), ms_words(k), ms_words(nxt)
        for n in range(min(12, len(a) - 1), 0, -1):  # the end of k is the start of nxt
            m = same(a[-n:], mb[:n + 3])
            if m and len(loose(a[-n:])) >= 6 and loose(ma[-m:]) != loose(mb[:m]) and not same(b[:n + 3], mb[:m]) \
                    and fit(k, a[:-n]) + fit(nxt, mb[:m] + b) > fit(k, a) + fit(nxt, b) + 0.05:
                ws = ' '.join(text[k]).split()
                cut = [j for j, w in enumerate(ws) if norm(w)][-n]
                text[k], text[nxt] = [' '.join(ws[:cut])], [' '.join(ws[cut:])] + text[nxt]
                break
        a, b = ed_words(k), ed_words(nxt)
        for n in range(min(12, len(b) - 1), 0, -1):  # the start of nxt is the end of k
            mm = next((x for x in range(1, min(len(ma), n + 3) + 1) if loose(ma[-x:]) == loose(b[:n])), 0)
            if mm and len(loose(b[:n])) >= 6 and loose(mb[:mm]) != loose(ma[-mm:]) and \
                    not any(loose(a[-x:]) == loose(b[:n]) for x in range(1, n + 4)) \
                    and fit(k, a + ma[-mm:]) + fit(nxt, b[n:]) > fit(k, a) + fit(nxt, b) + 0.05:
                ws = ' '.join(text[nxt]).split()
                cut = [j for j, w in enumerate(ws) if norm(w)][n - 1] + 1
                text[k], text[nxt] = text[k] + [' '.join(ws[:cut])], [' '.join(ws[cut:])]
                break
    if ed == 'pts':
        # PTS prints few end lines (`Apaṇṇakajātakaṁ paṭhamaṁ.`, `Majjhimo paṇṇāsako.`): what fell on one belongs to a
        # neighbour, the start of the next segment's text or the end of the one before (ja163:3.1 `Yan nu`)
        for i, k in enumerate(allk):
            ws, mw = ' '.join(text[k]).split(), ms_words(k)
            end_line = colophon(ms_text.get(k, '')) or 1 < len(mw) <= 4 and ordinal(mw[-1]) and not head_key(k)
            if not ws or not end_line or set(map(norm, ws)) & set(mw) and len(ws) <= len(mw) + 1:
                continue
            # a verse line that ends in `samattā` is no end line: what fell on it is its own text when it reads as
            # its ms text, letters compared (PTS snp4.12:4.4 `diṭṭhi hi tesam pi tathā samattā. 882.`, ms `Diṭṭhī hi
            # tesampi tathā samattā.`: `tesam pi` and the verse number had made it longer than the ms line)
            own = ''.join(w for w in map(norm, ws) if not w.isdigit())
            # or it opens with the end line and goes on with what PTS prints after it (end_title_split: sn22.92:2.8
            # `Theravaggo catuttho || Tatruddānam bhavati`)
            head = ''.join(w for w in map(norm, ws[:len(mw)]) if not w.isdigit())
            # or with the sutta's name, its ordinal printed as `niṭṭhitaṃ` (PTS snp1.10:17.5 `ĀḶAVAKASUTTAṂ NIṬṬHITAṂ.`,
            # ms `Āḷavakasuttaṁ dasamaṁ.`)
            tw = title_of(mw) or []
            name = ''.join(map(norm, ws[:len(tw)]))
            if difflib.SequenceMatcher(None, own, ''.join(mw), autojunk=False).ratio() >= 0.8 or \
                    difflib.SequenceMatcher(None, head, ''.join(mw), autojunk=False).ratio() >= 0.8 or \
                    tw and tw != mw and difflib.SequenceMatcher(None, name, ''.join(tw), autojunk=False).ratio() >= 0.8:
                # its first word broken at a line end stays whole (PTS an1.60 `Accharā- saṅghāta-vaggo chaṭṭho`)
                prv = next((x for x in reversed(allk[max(0, i - 3):i]) if text[x]), None)
                pw = ' '.join(text[prv]).split() if prv else []
                if pw and re.search(r'[^\W\d_]-$', pw[-1]) and ''.join(mw).startswith(norm(pw[-1]) + norm(ws[0])):
                    text[prv], text[k] = ([' '.join(pw[:-1])] if pw[:-1] else []), [pw[-1] + ' ' + ' '.join(ws)]
                # what follows it that opens the next sutta's text goes there (PTS snp5.16:4.7
                # `MOGHARĀJAMĀṆAVAPUCCHĀ NIṬṬHITĀ. 1120. "Jiṇṇo 'ham asmi`, snp5.17:1.1 `“Jiṇṇohamasmi abalo …`)
                ws = ' '.join(text[k]).split()
                j = len(tw) if tw and tw != mw else len(mw)
                while j < len(ws) and (not norm(ws[j]) or norm(ws[j]).isdigit() or END_TITLE.search(norm(ws[j]))):
                    j += 1
                nx = next((x for x in allk[i + 1:i + 6] if ms_words(x) and not head_key(x)), None)
                r = ''.join(map(norm, ws[j:]))
                if j and len(r) >= 6 and nx and sutta_of(nx) != sutta_of(k):
                    m = ''.join(ms_words(nx))
                    have = ''.join(map(norm, ' '.join(text[nx]).split()))
                    if difflib.SequenceMatcher(None, r, m[:len(r)], autojunk=False).ratio() >= 0.8 and \
                            not have.startswith(m[:6]):
                        text[k], text[nx] = [' '.join(ws[:j])], [' '.join(ws[j:])] + text[nx]
                continue
            nxt = next((x for x in allk[i + 1:i + 8] if ms_words(x) and not head_key(x)), None)
            prv = next((x for x in reversed(allk[max(0, i - 3):i]) if text[x]), None)
            if nxt and ''.join(ms_words(nxt)).startswith(''.join(map(norm, ws))):
                text[k], text[nxt] = [], [' '.join(ws)] + text[nxt]
            elif prv:
                text[k], text[prv] = [], text[prv] + [' '.join(ws)]
    if leftover_heads and body:
        text[body[-1][0]].append(' '.join(h for _, h in leftover_heads))

    n_full = n_seg = n_written = 0
    for p, keys in files:
        base = os.path.basename(p).replace('_root-pli-ms.json', '')
        rel = os.path.relpath(os.path.dirname(p), os.path.dirname(MS_DIR))  # sutta/sn/sn1 | vinaya/pli-tv-bu-vb/...
        parts = rel.split(os.sep)
        if parts[0] == 'vinaya':
            book = re.sub(r'\d.*$', '', base)  # pli-tv-bu-vb-pj1 -> pli-tv-bu-vb-pj, pli-tv-bu-pm
        elif parts[0] == 'abhidhamma':
            book = parts[1]  # abhidhamma/ds/ds1 -> ds
        else:
            book = parts[2] if len(parts) > 2 else base
        if write_books and book not in write_books:
            continue
        root = {k: (' '.join(text[k]) + ' ') if text[k] else '' for k in keys}
        n_seg += len(keys)
        n_written += 1
        n_full += sum(1 for v in root.values() if v)
        write(os.path.join(out_dir, 'root', 'pli', ed, rel, f'{base}_root-pli-{ed}.json'), root)
        v = {k: ' | '.join(vars_[k]) for k in keys if vars_[k]}
        write_or_drop(os.path.join(NOTES or os.path.join(out_dir, 'variant', 'pli'), ed, rel,
                                   f'{base}_variant-pli-{ed}.json'), v)  # the edition's footnotes: collate.py
        r = {k: ', '.join(refs[k]) for k in keys if refs[k]}
        write_or_drop(os.path.join(out_dir, 'reference', 'pli', ed, rel, f'{base}_reference-pli-{ed}.json'), r)
    # every edition word must be somewhere, once, in order inside its sutta (a sutta printed elsewhere moves whole)
    got = [i for k, _ in body for i in body_idx[k]]
    per = collections.defaultdict(list)
    for k, _ in body:
        per[sutta_of(k)] += body_idx[k]
    if sorted(got) != list(range(len(chunk.toks))) or any(x != sorted(x) for x in per.values()):
        raise SystemExit(f'{ed} {label}: edition words lost or reordered')
    n_heads = sum(len(t.heads) for t in chunk.toks) + len(leftover_heads)
    n_words = len(chunk.toks)
    report.append((ed, label, n_written, n_seg, n_full, n_words, n_heads, round(score, 3)))


def heads_as_text(toks, assign, body, headers):
    """An edition title line that is, word for word, one or more whole ms text segments (no subheading)
    ending just before where the line was placed (VRI ja152 verse marked subhead, Thai
    `atha vagguddānaṃ`) is text: its words are aligned like any other."""
    def seq(t):
        return ' '.join(w for w in map(norm, t.split()) if w)
    starts, ends, sub, flow = {}, {}, set(), ''
    for i, (k, v) in enumerate(body):
        q = seq(v)
        if not q:
            continue
        starts[len(flow) + 1], ends[len(flow) + 1 + len(q)] = i, i
        if is_subhead(k):
            sub.add(i)
        flow += ' ' + q
    flow += ' '
    tops = [' ' + seq(h) + ' ' for h in headers]

    def text_run(q, si):
        at = flow.find(' ' + q + ' ')
        while at >= 0:
            i, j = starts.get(at + 1), ends.get(at + 1 + len(q))
            if i is not None and j is not None and si - 3 <= j <= si:
                return len(q.split()) >= 5 or not sub & set(range(i, j + 1))  # a sentence may be an ms subheading
            at = flow.find(' ' + q + ' ', at + 1)
        return False

    out = []
    for t, si in zip(toks, assign):
        new = []
        while t.heads:
            c, h = t.heads[-1]
            q = seq(h)
            if c == 'num' or len(q.split()) < 2 or not text_run(q, si) or any(' ' + q + ' ' in x for x in tops):
                break
            t.heads.pop()
            new[:0] = [Tok(part, t.entry, glue=k > 0) for w in h.split() for k, part in enumerate(GLUED.split(w))]
        if new:
            new[0].heads, t.heads = t.heads, []
            new[0].para, t.para = t.para, None
            out.extend(new)
        out.append(t)
    return out


def title_fit(h, t):
    """how well the edition title h names the ms header t: the common start of the two titles without numbers,
    if it leaves no more than an ending of the shorter one (`sekhiyakaṇḍo` / `Sekhiyakaṇḍa`, `samaṇasaññā suttaṃ` /
    `Samaṇasaññāsutta`; not `dhātusaṃyuttaṃ` / `Dhātunānattasutta`)"""
    a, b = (''.join(w for w in map(norm, x.split()) if w) for x in (h, t))
    n = len(os.path.commonprefix([a, b]))
    return n if n >= 5 and n >= min(len(a), len(b)) - 2 else 0


def put_heads(heads, slots, text, para, ms_text=None):
    zero = [k for k in slots if k.split(':')[1].startswith('0.')]
    nums = [k for k in slots if not k.split(':')[1].startswith('0.')]

    def by_class(c):
        if (c == 'num' and nums) or not zero:
            return nums[0]
        if len(zero) >= 3:
            return {'above': zero[0], 'vagga': zero[-2]}.get(c, zero[-1])
        if len(zero) == 2:  # ms: 0.1 nikāya, 0.2 vagga
            return zero[0] if c == 'above' else zero[1]
        return zero[0]
    for c, h in heads:  # a title that names an ms header (0.x or a leading N.0 subheading) goes there, the rest
        # by its class; in printed order
        fit = {k: title_fit(h, ms_text.get(k, '')) for k in zero + nums} if ms_text and c != 'num' else {}
        best = max(fit.values(), default=0)
        k = by_class(c)
        if best and fit.get(k) != best:
            k = next(k for k in zero + nums if fit[k] == best)
        text[k].append(h)
    if nums and para and not text[nums[0]]:
        text[nums[0]].append(para + '.')


PTS_SCAN = None
PTS_WORDS = []  # single misread words, pts-scan.json 'words'


def pts_scan(path, d):
    """PTS segments read from the printed edition where the GRETIL input lacks the text (pts-scan.json), written
    over what the build placed there. First case: the input jumps from SN 12.66 para 20 into SN 12.68 para 4, so the
    rest of SN 12.66 (with ahitāya dukkhāya at 13.10), SN 12.67 and the start of SN 12.68 were missing.
    Also single words the digital text misreads (pts-scan.json 'words': bukkhaṃ, ḍukkhaṃ, sukkhaṃ for the printed dukkhaṃ)."""
    global PTS_SCAN
    if not path.endswith('_root-pli-pts.json') or not d:
        return d
    if PTS_SCAN is None:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pts-scan.json')
        scan = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
        PTS_SCAN, PTS_WORDS[:] = scan.get('segments', {}), scan.get('words', [])
    for k in d:
        if k in PTS_SCAN:
            d[k] = PTS_SCAN[k]
    for w in PTS_WORDS:
        k = w['segment']
        if k in d:
            new = re.sub(r'(?<!\S)' + re.escape(w['digital']) + r'(?=[\s,.;:!?|’”\'"]|$)', w['print'], d[k], count=1)
            if new == d[k]:
                print(f"pts print word not found: {k} {w['digital']}", file=sys.stderr)
            d[k] = new
    return d


MANUAL = None


def manual_moves(path, d):
    """Words moved by hand from one segment to the next or the one before, in the same sutta file
    (compare/manual-moves.tsv: edition, from segment, to segment, the words exactly as the edition prints them).
    Segments between the two must be empty, so no word changes order. The words must end the segment when they go forward and start it when they go back; when the text no longer
    reads so (the edition or the build changed), the move is left out and said on stderr. Words are never added
    or dropped: the file's word count is checked."""
    global MANUAL
    if MANUAL is None:
        MANUAL = collections.defaultdict(list)
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'compare', 'manual-moves.tsv')
        if os.path.exists(f):
            for line in open(f, encoding='utf-8'):
                if line.strip() and not line.startswith('#'):
                    ed, src, dst, words = line.rstrip('\n').split('\t')[:4]
                    MANUAL[(ed, src.split(':')[0])].append((src, dst, words.strip()))
    m = re.search(r'([^/]+)_root-pli-([a-z]+)\.json$', path)
    if not m or not d:
        return d
    moves = MANUAL.get((m.group(2), m.group(1)), [])
    if not moves:
        return d
    count = lambda: sum(len(v.split()) for v in d.values())
    before, keys = count(), list(d)
    for src, dst, words in moves:
        i, j = (keys.index(src), keys.index(dst)) if src in d and dst in d else (0, 0)
        if i == j or any(d[k].strip() for k in keys[min(i, j) + 1:max(i, j)]):  # only over empty segments: no word changes order
            print(f'manual move left out, not neighbours over empty segments: {m.group(2)} {src} -> {dst}', file=sys.stderr)
            continue
        text = d[src].strip()
        forward = keys.index(dst) > keys.index(src)
        if forward and (text == words or text.endswith(' ' + words)):
            d[src] = (text[:-len(words)].strip() + ' ') if text != words else ''
            d[dst] = words + ' ' + d[dst].lstrip() if d[dst].strip() else words + ' '
        elif not forward and (text == words or text.startswith(words + ' ')):
            d[src] = (text[len(words):].strip() + ' ') if text != words else ''
            d[dst] = (d[dst].rstrip() + ' ' + words + ' ').lstrip()
        else:
            print(f'manual move left out, text no longer reads so: {m.group(2)} {src} -> {dst} {words!r}', file=sys.stderr)
            continue
        d[src] = '' if not d[src].strip() else d[src]
    assert count() == before, (path, 'manual moves changed the word count')
    return d


def write_or_drop(path, d):
    """an empty file is not written, and one left from an earlier build is removed"""
    d = pts_scan(path, d)
    if d:
        write(path, d)
    elif os.path.exists(path):
        os.remove(path)


def write(path, d):
    d = manual_moves(path, pts_scan(path, d))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
        f.write('\n')


# ---------------------------------------------------------------- catalogue

# Each edition volume is aligned whole against all SC books inside it (as for Thai), so no text
# can spill from one book into the next and no splitting on headings is needed.
# collection: [(first SC book number, last, BJT file prefix, VRI file)]
VOLUMES = {
    'dn': [(1, 13, 'dn-1', 's0101m.mul.xml'), (14, 23, 'dn-2', 's0102m.mul.xml'), (24, 34, 'dn-3', 's0103m.mul.xml')],
    'mn': [(1, 50, 'mn-1', 's0201m.mul.xml'), (51, 100, 'mn-2', 's0202m.mul.xml'), (101, 152, 'mn-3', 's0203m.mul.xml')],
    'sn': [(1, 11, 'sn-1', 's0301m.mul.xml'), (12, 21, 'sn-2', 's0302m.mul.xml'), (22, 34, 'sn-3', 's0303m.mul.xml'),
           (35, 44, 'sn-4', 's0304m.mul.xml'), (45, 56, 'sn-5', 's0305m.mul.xml')],
    'an': [(n, n, f'an-{n}', f) for n, f in enumerate(
        ['s0401m.mul.xml', 's0402m1.mul.xml', 's0402m2.mul.xml', 's0402m3.mul.xml', 's0403m1.mul.xml',
         's0403m2.mul.xml', 's0403m3.mul.xml', 's0404m1.mul.xml', 's0404m2.mul.xml', 's0404m3.mul.xml',
         's0404m4.mul.xml'], 1)],
}
LAST = {c: v[-1][1] for c, v in VOLUMES.items()}
# KN: (SC books, BJT file prefixes, VRI files); BJT has no Milindapañha. Apadāna is one text in all editions.
KN = [
    (['kp'], ['kn-khp'], ['s0501m.mul.xml']), (['dhp'], ['kn-dhp'], ['s0502m.mul.xml']),
    (['ud'], ['kn-ud'], ['s0503m.mul.xml']), (['iti'], ['kn-iti'], ['s0504m.mul.xml']),
    (['snp'], ['kn-snp'], ['s0505m.mul.xml']), (['vv'], ['kn-vv'], ['s0506m.mul.xml']),
    (['pv'], ['kn-pv'], ['s0507m.mul.xml']), (['thag'], ['kn-thag'], ['s0508m.mul.xml']),
    (['thig'], ['kn-thig'], ['s0509m.mul.xml']),
    (['tha-ap', 'thi-ap'], ['kn-ap'], ['s0510m1.mul.xml', 's0510m2.mul.xml']),
    (['bv'], ['kn-bv'], ['s0511m.mul.xml']), (['cp'], ['kn-cp'], ['s0512m.mul.xml']),
    (['ja'], ['kn-jat'], ['s0513m.mul.xml', 's0514m.mul.xml']), (['mnd'], ['kn-mn'], ['s0515m.mul.xml']),
    (['cnd'], ['kn-nc'], ['s0516m.mul.xml']), (['ps'], ['kn-ps'], ['s0517m.mul.xml']),
    (['mil'], [], ['s0518m.nrf.xml']), (['ne'], ['kn-nett'], ['s0519m.mul.xml']),
    (['pe'], ['kn-petk'], ['s0520m.nrf.xml']),
]
KN_BOOKS = [b for books, _, _ in KN for b in books]


def vb(side, parts):
    return [f'pli-tv-{side}-vb-{k}' for k in parts]


# Vinaya: Vibhaṅga, Khandhaka, Parivāra in the volumes of BJT and VRI; Pātimokkha (Dvemātikā) only in VRI,
# before its commentary
VINAYA = [
    (vb('bu', ['pj', 'ss', 'ay', 'np']), ['vp-prj'], ['vin01m.mul.xml']),
    (vb('bu', ['pc', 'pd', 'sk', 'as']) + vb('bi', ['pj', 'ss', 'np', 'pc', 'pd', 'sk', 'as']), ['vp-pct'],
     ['vin02m1.mul.xml']),
    (['pli-tv-bu-pm', 'pli-tv-bi-pm'], [], ['vin04t.nrf.xml|Kaṅkhāvitaraṇī']),
    (['pli-tv-kd'], ['vp-mv', 'vp-cv'], ['vin02m2.mul.xml', 'vin02m3.mul.xml']),  # Mahāvagga kd1-10, Cūḷavagga kd11-22
    (['pli-tv-pvr'], ['vp-pv'], ['vin02m4.mul.xml']),
]
VINAYA_BOOKS = [b for books, _, _ in VINAYA for b in books]
# Abhidhamma: (SC books, BJT prefixes, VRI files)
ABHI = [
    (['ds'], ['ap-dhs'], ['abh01m.mul.xml']), (['vb'], ['ap-vbh'], ['abh02m.mul.xml']),
    (['dt'], ['ap-dhk'], ['abh03m1.mul.xml']), (['pp'], ['ap-pug'], ['abh03m2.mul.xml']),
    (['kv'], ['ap-kvu'], ['abh03m3.mul.xml']), (['ya'], ['ap-yam'], [f'abh03m{n}.mul.xml' for n in (4, 5, 6)]),
    (['patthana'], ['ap-pat'], [f'abh03m{n}.mul.xml' for n in (7, 8, 9, 10, 11)]),
]
ABHI_BOOKS = [b for books, _, _ in ABHI for b in books]


def groups():
    """(collection, SC books, BJT prefixes, VRI files) for every edition volume"""
    for coll, vols in VOLUMES.items():
        for lo, hi, bjt_prefix, vri_file in vols:
            yield coll, [f'{coll}{n}' for n in range(lo, hi + 1)], [bjt_prefix], [vri_file]
    for books, bjt, vri in KN:
        yield 'kn', books, bjt, vri
    for books, bjt, vri in VINAYA:
        yield 'vinaya', books, bjt, vri
    for books, bjt, vri in ABHI:
        yield 'abhidhamma', books, bjt, vri


T2500_KN = {'kp': ['18Kh'], 'dhp': ['18Dh'], 'ud': ['18Ud'], 'iti': ['18It'], 'snp': ['18Sn'], 'vv': ['19Vv'],
            'pv': ['19Pv'], 'thag': ['19Th1'], 'thig': ['19Th2'], 'tha-ap': ['20Ap1', '20Ap2'], 'bv': ['21Bu'],
            'cp': ['21Cp'], 'ja': ['22J', '23J'], 'mnd': ['24Mn'], 'cnd': ['25Cn'], 'ps': ['26Ps'], 'mil': ['28Mi'],
            'ne': ['27Ne'], 'pe': ['27Pe'], 'pli-tv-bu-vb-pj': ['1V'], 'pli-tv-bu-vb-pc': ['2V'], 'pli-tv-kd': ['3V', '4V'],
            'pli-tv-pvr': ['5V'], 'ds': ['29Dhs'], 'vb': ['30Vbh'], 'dt': ['31Dht'], 'pp': ['31Pu'], 'kv': ['32Kv'],
            'ya': ['33Y1', '33Y2', '33Y3', '33Y4', '33Y5', '34Y6', '34Y7', '34Y8', '35Y9', '35Y10'],
            'patthana': ['36P1', '37P1', '38P2', '39P3', '39P4', '39P5', '39P6'] + [f'40P{n}' for n in range(7, 25)]}


def t2500_volumes(coll, inside):
    """World Tipiṭaka volumes of a group (the Pātimokkha is none of its 40 volumes)"""
    if coll in VOLUMES:
        n = [lo for lo, _, _, _ in VOLUMES[coll]].index(int(re.findall(r'\d+', inside[0])[0]))
        return {'dn': ['6D', '7D', '8D'], 'mn': ['9M', '10M', '11M'],
                'sn': ['12S1', '12S2', '13S3', '13S4', '14S5'],
                'an': ['15A1', '15A2', '15A3', '15A4', '16A5', '16A6', '16A7', '17A8', '17A9', '17A10', '17A11']}[coll][n]
    return T2500_KN.get(inside[0], [])


def coll_of(book):
    if book in VINAYA_BOOKS:
        return 'vinaya'
    if book in ABHI_BOOKS:
        return 'abhidhamma'
    return 'kn' if book in KN_BOOKS else re.match(r'[a-z]+', book).group()


def books_of(coll):
    if coll == 'vinaya':
        return VINAYA_BOOKS
    if coll == 'abhidhamma':
        return ABHI_BOOKS
    return KN_BOOKS if coll == 'kn' else [f'{coll}{n}' for n in range(1, LAST[coll] + 1)]


def bjt_book_files(bjt_dir, prefix):
    fs = [f for f in glob.glob(os.path.join(bjt_dir, prefix + '*.json'))
          if re.fullmatch(re.escape(prefix) + r'(-\d+)*\.json', os.path.basename(f))]
    # parts in order: dn-1, dn-1-3, dn-1-6 ... (numbers after the prefix; KN prefixes have none of their own)
    return sorted(fs, key=lambda f: [int(x) for x in re.findall(r'\d+', os.path.basename(f)[len(prefix):])])


def parse_only(s):
    books = []
    for part in s.split(','):
        part = part.strip()
        if part == 'kn' or part in KN_BOOKS:
            books += [('kn', b) for b in (KN_BOOKS if part == 'kn' else [part])]
            continue
        if part == 'abhidhamma' or (part in ABHI_BOOKS and part != 'vb') or part.startswith('abh-'):
            # 'vb' alone is the Vinaya's Vibhaṅga: the Abhidhamma's is abh-vb
            books += [('abhidhamma', b) for b in (ABHI_BOOKS if part == 'abhidhamma' else [part.replace('abh-', '')])]
            continue
        vin = [b for b in VINAYA_BOOKS if part == 'vinaya' or part in (b, b.replace('pli-tv-', ''))
               or (part in ('vb', 'pm') and b.split('-')[3:4] == [part])]
        if vin:
            books += [('vinaya', b) for b in vin]
            continue
        m = re.fullmatch(r'(dn|mn|sn|an)(?:(\d+)(?:-(\d+))?)?', part)
        if not m:
            raise SystemExit(f'--only: cannot read {part!r} (e.g. dn, mn1-50, sn1-56, an4, kn, dhp, vinaya, vb, pm, bu-vb-pj, abhidhamma, ds, abh-vb)')
        a = int(m.group(2) or 1)
        b = int(m.group(3) or m.group(2) or LAST[m.group(1)])
        books += [(m.group(1), n) for n in range(a, b + 1)]
    return books


def log(report):
    print('\t'.join(map(str, report[-1])), file=sys.stderr, flush=True)


def main():
    global MS_DIR
    ap = argparse.ArgumentParser()
    ap.add_argument('--bjt', required=True)
    ap.add_argument('--vri', required=True)
    ap.add_argument('--ms', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--only', default='dn,mn,sn,an,kn,vinaya', help='e.g. dn,mn,sn1-10,an4,kn,dhp,vinaya,vb,pm')
    ap.add_argument('--thai', help='E-Tipitaka palinew.sqlite (Siam Rath 1927)')
    ap.add_argument('--ref', help='bilara-data reference/pli/ms/sutta, for Siam Rath volumes')
    ap.add_argument('--mbu-pm', help="uisp/dhamma-book-for-general-public book 3 (03/), the Thai Bhikkhupātimokkha "
                                     "of Mahāmakuṭa, for th's pli-tv-bu-pm")
    ap.add_argument('--report')
    ap.add_argument('--eds', default='bjt,my,th', help='editions to build; mso = Mahāsaṅgīti as printed, for comparison')
    ap.add_argument('--mso', help='tipitaka2500.github.io/tipitaka (World Tipiṭaka 2005), for --eds mso')
    ap.add_argument('--pts', help='GRETIL 2_pali/1_tipit (PTS, Dhammakaya input), for --eds pts')
    ap.add_argument('--km', help='pali_pages.json: [volume, page, text] of the typed Khmer volumes, for --eds km')
    ap.add_argument('--notes', help="folder for the editions' footnotes, which collate.py puts into variant/pli/ms")
    a = ap.parse_args()
    eds = set(a.eds.split(','))
    global NOTES
    NOTES = a.notes
    MS_DIR = a.ms
    report = []
    asked = {b if c in ('kn', 'vinaya', 'abhidhamma') else f'{c}{b}' for c, b in parse_only(a.only)}
    for coll, inside, bjt_prefixes, vri_files in groups():
        books = asked.intersection(inside)
        if not books:
            continue
        ms = [p for b in inside for p in ms_files(a.ms, coll, b)]
        label = inside[0] if len(inside) == 1 else f'{inside[0]}-{inside[-1]}'
        if bjt_prefixes and 'bjt' in eds:
            files = [f for pre in bjt_prefixes for f in bjt_book_files(a.bjt, pre)]
            place(bjt_stream(files)[0], ms, 'bjt', a.out, label, report, books)
            log(report)
        if 'my' in eds:
            place(vri_stream([os.path.join(a.vri, f) for f in vri_files])[0], ms, 'my', a.out, label, report, books)
            log(report)
        vols = t2500_volumes(coll, inside) if 'mso' in eds else []
        if vols:
            vols = [vols] if isinstance(vols, str) else vols
            place(t2500_stream([os.path.join(a.mso, v) for v in vols]), ms, 'mso', a.out, label, report, books)
            log(report)
    if a.pts and 'pts' in eds:
        for coll, inside, files in pts_groups():
            books = asked.intersection(inside)
            if not books:
                continue
            ms = [p for b in inside for p in ms_files(a.ms, coll, b)]
            label = inside[0] if len(inside) == 1 else f'{inside[0]}-{inside[-1]}'
            place(pts_stream([os.path.join(a.pts, f) for f in files]), ms, 'pts', a.out, label, report, books)
            log(report)
    if a.km and 'km' in eds:
        for coll, inside, vols, *pat in km_groups():
            books = asked.intersection(inside)
            if not books:
                continue
            pre = (pat[0] if isinstance(pat[0], list) else [pat[0]]) if pat else None
            ms = [p for b in inside for x in (pre or [b]) for p in ms_files(a.ms, coll, x)]
            label = f'km{vols[0]}-{vols[-1]}:{inside[0]}-{inside[-1]}'
            place(km_stream(a.km, vols), ms, 'km', a.out, label, report, books)
            log(report)
    if a.thai and 'th' in eds:
        # SC books joined by the Siam Rath volumes they share (ja spans two, Apadāna and Bv/Cp share one)
        for coll in sorted({coll_of(b) for b in asked}):
            vols = {b: sya_volumes(a.ref, coll, b) for b in books_of(coll)}
            todo = [b for b in books_of(coll) if vols[b]]
            while todo:
                group = [todo.pop(0)]
                gv = set(vols[group[0]])
                grew = True
                while grew:
                    grew = False
                    for b in list(todo):
                        if vols[b] & gv:
                            group.append(b)
                            gv |= vols[b]
                            todo.remove(b)
                            grew = True
                books = asked.intersection(group)
                if not books:
                    continue
                group = [b for b in books_of(coll) if b in group]
                ms = [p for b in group for p in ms_files(a.ms, coll, b)]
                label = 'sya' + ','.join(map(str, sorted(gv))) + f':{group[0]}-{group[-1]}'
                place(th_stream(a.thai, sorted(gv)), ms, 'th', a.out, label, report, books)
                log(report)
    if a.mbu_pm and 'th' in eds and 'pli-tv-bu-pm' in asked:
        place(mbu_pm_stream(a.mbu_pm), ms_files(a.ms, 'vinaya', 'pli-tv-bu-pm'), 'th', a.out, 'mbu:pli-tv-bu-pm',
              report, {'pli-tv-bu-pm'})
        log(report)
    if a.report:
        with open(a.report, 'w', encoding='utf-8') as f:
            f.write('edition\tvolume\tfiles\tsegments\tfilled\twords\theadings\tmatch\n')
            for r in report:
                f.write('\t'.join(map(str, r)) + '\n')


if __name__ == '__main__':
    main()
