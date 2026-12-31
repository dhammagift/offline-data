# Pali editions on SuttaCentral ids

Pali root text of other editions, cut into the same segments and keys as SuttaCentral `ms`,
so a reader can switch between editions or show them side by side.

| edition | suffix | source | license |
|---|---|---|---|
| Buddha Jayanti Tipiṭaka (Sri Lanka) | `bjt` | [tipitaka.lk](https://github.com/pathnirvana/tipitaka.lk) `public/static/text/*.json` | CC BY-ND 4.0, attribution tipitaka.lk; text must be kept in sync, errors are reported to them, not fixed here |
| Chaṭṭha Saṅgāyana (Myanmar, VRI CST) | `my` | [VipassanaTech/tipitaka-xml](https://github.com/VipassanaTech/tipitaka-xml) `romn/*.mul.xml` | VRI |
| Syāmaraṭṭha (Siam Rath, Thai) 1927 | `th` | E-Tipitaka [ssutee/e-tipitaka-pc](https://github.com/ssutee/e-tipitaka-pc) `resources/palinew.sqlite` (Git LFS), 45 vols | no data license stated; attribution E-Tipitaka (Sutee Sudprasert), Siam Rath |
| Bhikkhupāṭimokkhapāli of Mahāmakuṭarājavidyālaya (Thai), in `th` for `pli-tv-bu-pm` only: Siam Rath has no Pātimokkha | `th` | [uisp/dhamma-book-for-general-public](https://huggingface.co/datasets/uisp/dhamma-book-for-general-public) book 3 (`03/`, a CSV per page) | no data license stated; attribution Mahāmakuṭarājavidyālaya, uisp (Hugging Face) |
| Mahāsaṅgīti Tipiṭaka Buddhavasse 2500 as printed (World Tipiṭaka, Dhamma Society 2005) | `mso` | [tipitaka2500.github.io](https://github.com/tipitaka2500/tipitaka2500.github.io) `tipitaka/*` | CC0 as published there; attribution World Tipiṭaka Project, Dhamma Society |
| Pali Text Society editions (Dhammakaya input) | `pts` | [GRETIL](https://gretil.sub.uni-goettingen.de/) `2_pali` | CC BY-SA 4.0, (C) PTS and Dhammakaya Foundation |

Licenses of all the texts: [dhammagift/LICENSE.md](../../LICENSE.md).

`ms` from [bilara-data](https://github.com/suttacentral/bilara-data) `root/pli/ms/sutta`, `vinaya` and `abhidhamma` gives only
the ids and the segmentation.

## Layout

```
dhammagift/root/pli/<ed>/sutta/sn/sn1/sn1.1_root-pli-<ed>.json        text
dhammagift/variant/pli/ms/sutta/sn/sn1/sn1.1_variant-pli-ms.json       readings of all editions, footnotes included
dhammagift/reference/pli/<ed>/sutta/sn/sn1/sn1.1_reference-pli-<ed>.json  pages and paragraph numbers
dhammagift/root/pli/<ed>/vinaya/pli-tv-bu-vb/pli-tv-bu-vb-pj/pli-tv-bu-vb-pj1_root-pli-<ed>.json  Vinaya, SC folders
dhammagift/root/pli/my/vinaya/pli-tv-bu-pm_root-pli-my.json                                       Pātimokkha
dhammagift/root/pli/th/vinaya/pli-tv-bu-pm_root-pli-th.json                                       Pātimokkha, Mahāmakuṭa
dhammagift/root/pli/<ed>/abhidhamma/ds/ds1/ds1.1_root-pli-<ed>.json                               Abhidhamma, SC folders
```

One file per `ms` file, same keys in the same order. A key the edition has no text for is `""`.

## Rules

- The edition text is not edited. BJT is transliterated from Sinhala to Roman, `th` from Thai script to Roman
  (`ṃ`, no capitals, as printed; Thai `ฯ` is `.`, a word broken with `-` at a line end is joined),
  `my` is used as VRI gives it. Peyyāla marks are written as in `ms` in all editions: `…pe…`, `…la…`, `…pa…`
  (BJT `-pe-`, Thai `ฯเปฯ`; `...` is `…`). Typos of the source stay (`th` an1.1 `paccassosasa`, a stray `<` or `{`); a vowel sign typed before its consonant
  or with none (BJT `ෙmathi…`, Thai `า`) is read as that vowel, Thai `บ` `ฃ` `ั` `๎` are read, tone marks dropped. Only markup is removed: `**bold**`, footnote marks `{1}`, `<pb/>`, `<note>`, paragraph numbers, and in the
  BJT Kathāvatthu the speaker marks `sa. pu:`, `pa. paṭiññā:`, `anu. pā:` (sakavādī / paravādī, question, assent).
- Every word of the edition goes to exactly one segment; joining the segments gives the whole edition text in its order
  inside every sutta (the build stops if not). A sutta the edition prints elsewhere in the book is the one exception
  to the book order: BJT Jātaka prints Khaṇḍahāla (ms `ja544` Candakumāra) right after Nimi (`ja541`). The edition's
  text is cut at its own sutta titles, each block goes to the ms sutta whose rare words it has (5 times more than
  any other, 200 words at least), and a block whose sutta gets no block in the book order is aligned to it on its own. Words `ms` does not have go to the neighbour segment, `ms` words the edition does not have
  leave the segment empty (peyyāla expanded on one side, abbreviated on the other).
- Headings and numbers are the edition's own: `0.1` saṃyutta / nipāta and higher titles, `0.2` vagga, `0.3` number and
  sutta title (`1. 7. 1. kalyāṇamittasuttaṃ` in BJT, `10. Nandiyasuttaṃ` in `my`, `paṭhamaṃ oghataraṇasuttaṃ` in `th`;
  Siam Rath numbers vaggas and suttas with ordinal words and prints no sutta titles in SN 45-56, there only its
  paragraph numbers `[355]` in reference/). AN `N.0` gets the edition number.
  A vagga title stands only where the edition prints it, at the first sutta of the vagga.
  Where ms joins several suttas in one file (`sn45.64-68`), the edition's titles of the inner suttas stay inline in the text.
- Variants: `"word → reading (sources)"`, several joined with ` | `, as in SC `variant-pli-ms`.
  Source abbreviations are the edition's: BJT `machasaṃ` (Chaṭṭha Saṅgāyana), `syā` (Thai), `sī.pavi`, `PTS`;
  `my` `sī.` (Sinhala), `syā.` (Thai), `pī.` (PTS), `kaṃ.`, `ka.`; `th` `ma.` (Myanmar), `yu.` (PTS), `sī.` (Sinhala).
- References: BJT `<tipitaka.lk file>.<page>` and `para<n>`; `my` `para<n>` and VRI page marks `M` (Myanmar), `V` (VRI),
  `P` (PTS), `T` (Thai) with volume.page; `th` `sya<volume>.<page>` (the same marks SC reference uses) and `para<n>`.
- Every edition is aligned one volume at a time against all ms books in it: BJT and VRI by the volumes in `VOLUMES`
  (DN and MN in 3, SN by vagga, AN by nipāta), Siam Rath by the volume found from the `sya` marks of the ms reference (AN 5, 6, 7, 9 have
  none there and are set in `SYA_VOLUME`). No text spills from one book into the next; only the books asked for are written.
- At a sutta boundary, edition words ms lacks go with the previous sutta up to the edition's own start of the next one
  (its title or numbered paragraph), the rest with the next sutta: the closing verses (uddāna) of mn9 stay in mn9.
  In the Thai source, centred lines that are no title (verse lines) are text.
- Where a sutta of ms ends with a line the edition lacks (`Paṭhamaṁ.`, a vagga end) and the edition opens the next one
  with words ms lacks (Thai `sāvatthīnidānaṃ.`), the edition's paragraph or heading starts the next sutta.

- Words printed with no space between them count as two (BJT `tīhi:accayaṃ`, `viditavedassa,purindadassa`, `rammā-agamā`,
  `samāno‘na`, `gotamaṃ’jinaṃ`); the text is written back as printed. An elision mark stays inside the word
  (`cattāro’me`, ms `cattārome`).
- An ms subheading inside a sutta at any depth (`dn8:5.0`, `dn16:1.4.0`, `N.0 Tassuddānaṁ`) takes only edition words that match it; edition text
  ms lacks before it (a reading, a vagga end line) closes the previous segment. An edition subheading lands there.
- Section end lines (`paṭhamo paṇṇāsako samatto`, `… niṭṭhitaṃ navamaṃ`, BJT `navapurāṇavaggo pañcadasamo.`,
  `paṭhamo paṇṇāsako.`) are text, not titles of what follows; one printed as a title goes to the empty ms line that
  starts with the same word (`sn35.155:2.9`), not to `Tassuddānaṁ`.
- An edition title line that is word for word one or more whole ms text segments just before the place it fell on
  is text (VRI marks the ja152 verse `subhead`; Thai prints `atha vagguddānaṃ` as a title).
- Where the titles follow their text (BJT Jātaka, Theragāthā, Therīgāthā, Vimānavatthu, Petavatthu: verse, then
  `macchajātakaṃ.`; found per vagga: text before the first title, no text after the last) they are end lines and go
  with their own text, as ms `Macchajātakaṁ pañcamaṁ.`; before, each was the title of the next one.
- Words of an edition end line (`upālipucchākathā niṭṭhitā`) and of an ms subheading or end line (`kd11:1.0.1
  1. Tajjanīyakamma`, `pvr8:11.1 Uposathādipucchāvissajjanā niṭṭhitā`) are no unique anchors: they repeat a title
  printed at the other end of the section, and anchored there a whole section went to its neighbour (kd9, kd11,
  pvr8). They still match in the word by word comparison.
- In a gap too long for difflib, an anchor whose place on the two sides differs by more than a third of the gap is
  dropped: a look-alike line (kd13 `(yathā heṭṭhā tathā vitthāretabbaṁ)`) sent 1200 words astray.
- Compounds spaced differently (`yoniso manasikāro`, ms `yonisomanasikāro`; `tena hāvuso`, ms `tenahāvuso`) are
  matched as one word.
- ms `<b>…</b>` (the lemma in Niddesa, Paṭisambhidāmagga, Nettippakaraṇa) is no part of the words compared.
- An edition title goes to the ms header it names (`sekhiyakaṇḍo` to `0.3 Sekhiyakaṇḍa`, `samaṇasaññā suttaṃ` to
  `Samaṇasaññāsutta`, not `Samaṇasaññāvagga`: the longest common start of the whole titles, leaving no more than an
  ending), a 0.x or the leading `N.0` subheading (VRI Kathāvatthu `1. Vādayuttiparihāni` to `kv1.2:1.0`), else by
  its class (above, vagga, sutta); in the order printed.
- A 0.x of ms that is a sentence (Vinaya `sk1:0.6` "Ime kho panāyasmanto sekhiyā dhammā uddesaṁ āgacchanti.") is text.
- The sutta title anchors the alignment before the first text segment, after the ms subheadings that open the sutta
  (Vinaya `pc1:1.0.1` Namo, `1.0.2` Ime kho…).
- Edition words that are word for word an ms segment left empty right before or after their segment go there
  (VRI prints "Ime kho panāyasmanto … āgacchanti." after the title, BJT before it).
- A leading `N.0` that ms gives a title takes the edition's first words when they are that title (VRI Pātimokkha
  `Pubbakaraṇaṃ-4`, the number of items glued with `-`).
- Glued in the sources and split: `…pe…` (VRI `nissajjitabbaṃ…pe…`), `,–` (BJT `gotama,–na`), `.‘‘` (VRI
  `jānāhī’’ti.‘‘Suṭṭhu`).
- Thai title lines are recognised by the last word only (`…suttaṃ`, `…vaggo`, `…kathā`); verse lines are text. A
  one-word line naming a section, `anusayavāro`, `paṭiccavāro`, is a title too: Siam Rath prints it before the
  section, ms `Anusayavāro.` after it, and anchored there the Yamaka's Thai text went a whole section down. Not
  `ekādasamaṃ bhāṇavāraṃ` (an end line) nor a verse line ending in -varo (Jātaka uddāna `… sigālavaro`).
- An empty ms heading (0.x, N.0) takes its title, word for word, from the end of the text segment before or the start
  of the one after (VRI vb17 `Ekakaṃ. 2. Dukamātikā (1)`, BJT dt1.2 `abbhantaramātikā. pañcakkhandhā`); an N.0
  heading keeps only its title, and edition text after it that is the next segment's goes there (BJT
  patthana1.2:6.0 `ārammaṇa kusalañca dhammaṃ paṭicca …`).
- Bare numbers are not used to align (`dn29:8.0` Thai `3`).
- A heading ms repeats as the first words of its text (`patthana2.1:41` `Hetu` / `Hetu dhammo …`, `dn34:1.2` `Eko
  dhammo` / `Eko, āvuso, dhammo …`) stays in the text of an edition that prints those words once.
- A boundary a few words off goes back: the start of the next ms segment at the end of this one, or the end of the one
  before at its start, goes over when the neighbour lacks those words and both segments then read closer to ms
  (BJT `dn2:70.1` `… balamattā, so aparena samayena …`; spacing and ṃ/ñ aside, `bhattañcassa` = `bhattaṁ cassa`).
- Two words glued by a quote or an elision mark across an ms boundary are split there, when the halves are the last
  word of one segment and the first of the next (BJT `dn23:23.48` `evamāha’purato`, `mn56:24.2` `so’dāni`,
  `thig13.4:7.1`, `kv1.1:37.2`, `pe6:51.3`); an elision inside a segment (`cattāro’me`) stays one word.
- An ms `Namo tassa…` that opens a sutta takes no edition words but the edition's own Namo tassa: words that are
  not (the first line of the text, `ya2.1.1:1.1`; `vv1:1.1` Thai `pīṭhante`) go on to the next segment, and an
  edition Namo tassa printed in the next title line comes back with the title before it (Siam Rath Paṭṭhāna
  `anuloma dukattikapaṭṭhānaṃ namo tassa…`). A Namo tassa said in the text (`dn21:2.10.8`) is no opening.


## Readers that lost text (found and fixed 2026-12-10)

The build's own rule (every word of the edition in exactly one segment) only covers what a reader reads. An
independent count of the raw sources (tags stripped, words counted per book, no code of this build) found four
readers that left Pali out, and one that glued two words; all fixed, words of the raw text == words in our files:

- PTS Jātaka: a verse run over a page break goes on in a `<span class="blue">` with no `Ja_` number; the reader took
  numbered spans only. 119 verse halves, 1 098 words (ja131:1.3 `tasmā harāmi bhusaṃ aḍḍhamānaṃ,`).
- PTS title rule: a short indented line was taken for a heading when its first or last word only began like a title
  (`pucch-`, `vagg-`, `sutt-`), so verse lines went: `pucchāmi taṃ Bhagavā, brūhi me taṃ` (snp5.5:1.1),
  `vaggesu na vaggasārī`, `suttā jāgaritaṃ seyyo` (iti47:3.3). Now only a title's own last word counts
  (`…vaggo`, `…suttaṃ`, `…pucchā`, `…niddeso`) and the English `Chapter`/`Book` first word: 22 verse lines, 92 words.
  End lines it used to drop (`Naḷavaggo paṭhamo`) are text now, as said above; with them SN 23.19-34, SN 48.29 and
  AN 1 suttas that were empty in PTS get their text back (it had been run into the sutta before).
- MSO: the reader took `<h3>` and `<p>` only; 50 `<h2>` headings (dn30, dn34, Dhammasaṅgaṇī), 81 words.
- Thai Pātimokkha (Mahāmakuṭa): Pali words the OCR wrote with a Thai-only sign went out with the Thai
  (`อธิกรณ์` adhikaraṇaṃ, `ปาจิตฺติย์`, `ในสิยมิสฺสกํ` kosiyamissakaṃ; `MBU_PM_TH_FIXES`), and a bracket with Pali only
  (p. 70 `(เอวํ วเทยฺย)`) went out with the Thai responses: 9 words.
- Siam Rath: a footnote mark between a space and a word took the space with it, so two words became one
  (`mahārājā <๑>bhagavato` → `mahārājābhagavato`, kd1:4.4.4): 24 places split again.

VRI, BJT and the Khmer volumes lost nothing. Breaks (check_segments, words): PTS 1 883 → 1 934 (the end lines kept),
peyyāla 8 179 → 7 974; Thai and MSO unchanged.
## Alignment

Words are compared without diacritics and punctuation. Anchors first: words that occur once in both texts and the
sutta titles together with the vagga number (titles repeat across peyyāla vaggas), then the gaps between anchors
(patience diff). A gap with no such word (SN 34 is one formula repeated) is anchored by 2-, 3-, 5-word runs that
occur once, then by words that occur the same few times on both sides; without that the gap was spread evenly and
Thai SN 34 ran half a segment behind.

A volume is aligned as a whole, so a word unique in the volume is an anchor even where the edition prints two
near-equal lines in the other order (sn35.229: ms 1.6 ends `nātivattati`, 2.3 `nātivattatīti`, BJT the other way
round). The crossing anchor glued BJT 1.6-2.3 into 1.6 and left 2.1-2.3 empty. A sutta where one segment holds more
than twice its ms words (+8) while ms text segments of it got nothing is aligned again on its own, where the words of
the lines between (`jivhāviññeyyā`, `manoviññeyyā`) outnumber the crossing one; the new result is kept only when
fewer segments stay empty and no fewer words match (`realign_glued`). 73 suttas, 577 segments filled (BJT 31
suttas / 267, `my` 1 / 4, `th` 26 / 170, `pts` 15 / 136, `mso` none), none further from ms: sn24.5 (34 empty before, 7 after: BJT 1.3-1.12 had held the repeat of 3.20), an5.223, ps1.5, dn9, sn35.160.
Two flags this adds to `shifts.json` are in place: BJT prints in ms sn37.5 and sn37.15 two suttas (`anuruddhasuttaṃ`,
then `kodhanasuttaṃ`), ms has one; the second, which ms lacks, now closes the sutta in 2.5 instead of standing in 2.1-2.4.

The start of a sentence left before a passage the edition does not print goes on with the rest of it
(`gap_fragments`): PTS dn22 has no appiya / piya passage (ms 18.27-18.32), and `Katamañ ca bhikkhave`, the opening of
the next question, stood in 18.27 with `yam p' icchaṃ na labhati …` in 18.33. A segment that got only a short piece
(up to 4 words, at least 6 letters, no closing stop) which the ms segment after the empty ones begins with, and its
own ms text does not, goes there when the edition text there begins in lower case and the piece with its next words
reads as that ms segment does. 38 places: PTS 34 (mostly the opening of a sutta left at the end of the one before,
`Ekam antaṃ`, `Dasa yime`, `Sīla-vipatti`), Siam Rath 3 (Paṭṭhāna), BJT 1 (an5.131). Applied by an A/B build of the
whole canon (with and without the rule), so the data took only this rule's changes.

A block of text one segment took from the segments after it, leaving them empty (`realign_window`): Siam Rath
ya10.2.1 86.1 held 86.1-115.1, BJT an4.102 3.2 held 3.2-4.4. Such a segment (more than twice its ms words, +8, with
an empty ms segment among the next 15) starts a window of 30 segments, matched with ms word for word; the words
between matched ones are cut between segments where their letters read most like ms. The window is taken only if it
fills a segment that was empty, every segment it fills matches at least half its ms words, and no segment reads less
like its ms text than before (without these: PTS iti81, sn12.51, dn19, BJT sn12.35 and Thai Vinaya went wrong).
150 segments in 11 suttas: Siam Rath ya10.2.1, ds2.1.1, an7.70, ud5.5; BJT mn136, vb5, an4.102, an7.70, an5.131,
sn8.7; PTS ud8.5. Applied by an A/B build of the whole canon; every change read against ms.

The window also opens when the empty segments stand before the overloaded one, not after it (BJT mn97 18.6 held 18.1-18.4, its 17.5 words spread over 17.5-18.5): it then starts at the filled segment before the empty ones. 25 segments: BJT mn97, PTS sn40.10, Siam Rath patthana1.10.

A half-verse or a line the edition marks off with `||` in the segment before an empty one goes to that segment (`danda_split`) when the words after the `||` (all, or up to the next `||`) read as its ms text (0.8) and the words before do not read worse: PTS sn12.34 2.4 held 2.5 (`anāgatam pi addhānaṃ …`), sn22.5 4.1 held 4.2 (`Saññam abhinandati`). 10 segments, all PTS: sn3.20, sn12.34, sn12.62, sn22.5, sn22.48. The uddāna lines PTS prints at the end of a vagga (sn14.29 3.5 `… || Dasaṅgena ca sattamam || || Kammapathavaggo tatiyo`) come as headings and are not reached by it.

A chain of headings the edition prints as one line, in one ms heading, is cut again into the ms headings of that run
(`place()`, after the end lines): MSO patthana3.1 114.0.5 `Hetuduka, Vedanāttika Sukhāyavedanāyasampayuttapada
Paṭiccādivāra Paccayacatukka Hetu`, ms 114.0.1-114.0.5 one heading each. The cut is the one where most words match
their own heading (a spelling apart, `Saṃkiliṭṭhattika` / Saṅkiliṭṭhattika, and an edition word that starts with the
ms word, VRI `Hetupaccayo` / Hetu, count as a match); a word that matches none stays with the heading before it.
Only when the whole chain came in one heading with two words or more over its own, and no heading loses a word it
matched; 0.1 (the name of the book) and a `Namo tassa…` line are left out (Siam Rath bv12 `dasamo padumuttara
buddhavaṃso` is 0.2, not 0.1 Buddhavaṁsa; BJT an10.119 `paṭhama paccorohaṇī suttaṃ` is no Paccorohaṇivagga). 3079
segments in 96 suttas: VRI 2378, MSO 699, BJT 2; Paṭṭhāna 2946, Yamaka 106, Dhammasaṅgaṇī 11, Kathāvatthu 8,
Vibhaṅga 6, Vinaya pj1 2.

The closing `ti` of a quotation that PTS prints as a word of its own goes back to the segment it closes
(`quote_ti_back`): PTS an1.5 `… pariyādāya tiṭṭhati ti. 6.` put `ti` in 1.3 `Pañcamaṁ.`, sn34.50 1.8 `ti || || (51)`.
When the first word of a segment is `ti`, its own ms text does not start with ti / iti, and the ms text of the
segment before ends a quotation (`…”ti`, or its last word is the edition's word before with ti), the `ti` and the
danda after it go back; a sutta number stays. Not after a verb in -ti with no quotation (BJT an10.199-210 `sappatisso
hoti …`). 3026 segments in 1570 suttas: PTS 2926, BJT 100; with it the sutta numbers and the `Sāvatthi` lines that
followed the `ti` came to the start of their sutta (an6.107 `Tayo 'me`, sn26.1 `1-3 Sāvatthi`).

A segment that holds its own line and the next one, with the next ms segment left empty and no `||` to cut at
(`tail_split`): PTS snp4.12 4.3 held 4.4 `diṭṭhi hi tesam pi tathā samattā`, dn22 22.11 held 22.12-13; most often a
title at the end of a section (BJT `[sāriputta sīhanādo]` dn16 1.16.0, `tatruddānaṃ`, Thai Paṭṭhāna
`kusalattikahetudukaṃ`). The words are cut where the head still matches its own ms line as well as the whole did and
the tail matches the empty one (letters, ratio ≥ 0.8; up to two empty lines). Not inside `[ ]` (BJT dn16 1.3.7), not a
block over 80 words (the cut search is cubic: the Paṭṭhāna hung for 2 hours). Into an ms heading (`….0`, `….0.1`) only
a title: not `… niṭṭhitā` (VRI kd9 7.14.32), not the start of the text under it (Thai ds1.2 41.0 `sañañojaniyā`), not a
label that closes a section before, which BJT prints after a section (Yamaka `(anuloma okāsa)` closes 'Anulomaokāsa',
not the next 'Anulomapuggalokāsa'; ds2.3.2 `ganthagocchakaṃ`); checked on the best cut only. 716 empty segments
filled (1651 with their references): BJT 358, Siam Rath 284, PTS 68, VRI 6.

Words that PTS prints with a dash and no space between them (`GLUED`, 2026-12-23): `āmantesi:-Tasmātiha` (mn123:2.18),
`āmantesi:--Bhikkhavo` (an4.1:1.3), `paṭisañcikkhati--kāyaduccaritassa` (an4.121:6.2), and a word after `?` or `!`
(`vā?kathaṃ`, mn84:5.44), were one token, so the second word could not go to its own ms line and both made a
variant that is none (`vadāmiye pi`, `etad ahosiassutavā`). They are two tokens now. Not inside a word (one hyphen is a
compound), not the abbreviation mark `--pe--`, not BJT `vā?ti`. 537 segments of PTS in 86 suttas and 4 of BJT
(cnd19, cnd23); every change raised or kept the fit to ms, none lowered it; breaks 1 125 → 1 091 (AN 90 → 61, MN 52 →
48, DN 56 → 55), no new one; 52 variant files lost a false PTS variant. Tried and left out: joining PTS's separate
`ti` to its word (`bodhāyā ti`) would fix 12 breaks but rewrite 43 000 segments of PTS's text.

PTS prints a vagga's end line right after the text, on one line with it (`end_title_split`, 2026-12-24): sn22.92:2.6
`… suvimuttan ti || || Theravaggo catuttho`, an2.31:1.13 `… paññāvimuttī ti. Bālavaggo tatiyo.`. When the next ms
segments within three are a short end line (`Theravaggo catuttho.`, a word ending in vaggo, saṁyuttaṁ, paṇṇāsako,
nipāto, or starting samatt-/niṭṭhit-) and are empty, the end line and what follows it move there. 295 segments of PTS in
82 suttas, none fitting ms worse; breaks 1 091 → 1 053, no new one.

A repeat that ms abbreviates with `…pe…` and an edition prints in full (`realign_pe`, 2026-12-24): PTS mn60:7.2
`Tatra gahapatayo … Na-tthi dinnaṃ … pavedentīti`, ms `‘natthi dinnaṁ …pe… ye imañca lokaṁ`. Book-wide the full text
matched the first occurrence (5.2) and the paragraphs between went into 5.2-6.5. Each sutta with `…pe…` in ms is
aligned again on its own with the peyyāla read as the words between its neighbours at their last earlier occurrence
in the sutta (`pe_expanded`), kept only when its segments then hold more of their own ms words (+10 and +5%) and no
word goes into an ms heading. Expanding book-wide was tried and dropped: it made 15 PTS suttas worse (an10.21, mn136),
the repeated words no longer anchoring. Breaks 1 053 → 1 023 (MN 48 → 20), no new one.

Siam Rath prints a paragraph again (dn29 4.12-5.9, then 5.10-6.1): `realign_window` re-cuts such a window, and since
2026-12-24 its two checks read a segment's letters too (`ñāyaṃ ārādhessatīti` for ms `ñāyamārādhessatī’ti`, `evañhetaṃ`
for `Evaṁ hetaṁ`); after a window is taken the next segment is looked at again (dn29 7.5 held 7.6-7.12 otherwise), and
a heading gets no word when other ms words stand in the gap (9.10's `hotīti` went to 10.0). 564 segments, none fitting
ms worse; breaks 1 023 → 990 (DN 55 → 35), no new one.

A formula repeated with only a name changed can pull a sutta a block off (`realign_dp`, 2026-12-25): PTS sn55.6
`Yadā mayam bhante Bhagavantaṃ suṇāma Kosalehi Malle cārikam pakkamissatī ti …`, where PTS shortens some repeats (5.3
held 4.6-5.3); PTS, BJT and Siam Rath an2.112 print its two cases the other way round (1.3 held an2.113:1.1-1.3). A
sutta, with the suttas before and after it, that has an empty ms text segment and one holding more than 1.5 times its
ms words (+5) is cut again as a whole: its words in order into its segments in order, a piece scored by its words
found in the segment's ms text less half a point for each word too many or too few, the best cut over the group won by
dynamic programming (cuts 12 points behind the best are not followed); a tie keeps the old cut. Kept only when the
segments hold more of their own ms words (+5 and +3%), fewer ms text segments are empty, no sutta of the group fits
less, the words stay in order with those around (a Paṭṭhāna sutta has segments in two places) and no word goes into a
heading. 1 389 segments in 165 suttas, 61 fitting ms better, one worse (PTS an10.225-228 by a word); breaks 990 → 970,
13 new of one or two words at a segment's edge next to paragraphs it filled.

Since the same day a group longer than 400 segments is cut in windows (±10 segments around each stretch of empty
or swollen segments, stretches more than 20 apart apart), and a segment counts as swollen above 1.2 times its ms
words +4: PTS dn23 11.22 held 11.23-11.25 with 11.27-11.32 empty, PTS sn49.1-12 2.8 held the uddāna of 4.1-4.3.
Counting words in order instead of as a bag was tried and dropped (it refused BJT sn35.75 9.1-10.1, a right cut).
4 258 segments in 166 suttas, none fitting ms worse; breaks 970 → 898, 55 new of 1-3 words at an edge next to
segments filled.

The edition's `Namo tassa…` at the end of the book's title line in a 0.x slot (Siam Rath pj1 `vinayapiṭake
mahāvibhaṅgassa paṭhamo bhāgo namo tassa …`, BJT kd11) goes to the empty ms line Namo tassa… among the sutta's first
two segments, unless title words follow it. `realign_dp` also takes a segment left with one word of four or more ms
words as empty (PTS sn54.11:2.6 `ti`). 704 segments in 58 suttas; breaks 898 → 867.

`realign_dp` tries three cuts of a group: the first way (one bag of words) and two that weigh an empty segment
and split a word at a closing quote (`bhavissatī’ti` counts as `bhavissati` and `ti` too); each passes the same
gates, the best that passes is kept (PTS sn55.6 13.2 `Kosalehi Sāvatthiṃ`, shortened by `Kāsīhi Vajjī || pe ||`).
A word broken at a line end (`na-` / `tthi`, no quote) goes with its end. The PTS end-line rule keeps a sutta's
end title (`ĀḶAVAKASUTTAṂ NIṬṬHITAṂ.`) and moves words after it that open the next sutta into its first segment.

`viewer/find_shifts.py` (from the f3 session) lists segments that still carry words of a neighbouring ms segment:
168 before these rules, 51 after; with one-word shifts counted (f3 session) 167, then 57 in the nikāyas; after a
review of those by eye 29 in the nikāyas (100 with KN); after a review of KN 27 + 53 = 80; with Vinaya Vibhaṅga 83, 2 of them Vinaya; with the whole Vinaya 106: the 18 in Khandhaka and Parivāra are all in
place (titles spaced otherwise, `Dvemāsā` / `dve māsā`, or repeating the next line)
(both Thai readings: `np4:1.14` word order, `ss1:3.7.4` printed in full where ms abbreviates). The rest are real readings (`an8.85` nimmalo, `sn48.37` word
order), compounds spaced differently (`yoniso manasikāro`), and BJT elision marks that look like a glued word
(`dn23` ’purato, `mn56` so’dāni). Many of the rest only look like a shift to the check: the same words on both
sides of a boundary (`ps1.1:576.1` samantacakkhūti), an edition title that repeats the first line (`ne23:0.4`),
word order (`thig11.1:7.3` na tvaṃ, all three editions against ms), a sentence the edition has twice (`ps1.7:7.3`).
Run it after every build: `python3 viewer/find_shifts.py viewer/data viewer/data/shifts.json`. `report.tsv`: segments filled and share of edition words matched exactly.

## Run / sync

```
git clone --depth 1 https://github.com/pathnirvana/tipitaka.lk
git clone --depth 1 --filter=blob:none --sparse https://github.com/VipassanaTech/tipitaka-xml && git -C tipitaka-xml sparse-checkout set romn
git clone --depth 1 --filter=blob:none --sparse https://github.com/suttacentral/bilara-data && git -C bilara-data sparse-checkout set root/pli/ms/sutta reference/pli/ms/sutta root/pli/ms/vinaya reference/pli/ms/vinaya root/pli/ms/abhidhamma reference/pli/ms/abhidhamma
curl -LO https://media.githubusercontent.com/media/ssutee/e-tipitaka-pc/master/resources/palinew.sqlite
mkdir -p mbu-pm && for p in $(seq 1 113); do f=$(printf '03%04d.csv' $p); curl -sSfL -o mbu-pm/$f \
  https://huggingface.co/datasets/uisp/dhamma-book-for-general-public/resolve/main/03/$f; done
python3 dhammagift/root/build/build_editions.py \
  --bjt tipitaka.lk/public/static/text --vri tipitaka-xml/romn --ms bilara-data/root/pli/ms/sutta \
  --thai palinew.sqlite --ref bilara-data/reference/pli/ms/sutta --mbu-pm mbu-pm \
  --out dhammagift --notes notes --only dn,mn,sn,an,kn,vinaya,abhidhamma --report dhammagift/root/build/report.tsv
```

Done: the whole canon. DN, MN, SN, AN, KN, the Vinaya: Vibhaṅga (Bhikkhu, Bhikkhunī), Pātimokkha, Khandhaka
(kd1-22), Parivāra, and the Abhidhamma (about 8 min).
Abhidhamma: BJT `ap-dhs`, `ap-vbh`, `ap-dhk`, `ap-pug`, `ap-kvu`, `ap-yam`, `ap-pat`; VRI `abh01m`, `abh02m`,
`abh03m1`-`11`; Siam Rath 34-45. `--only abhidhamma` or a book (`ds`, `dt`, `pp`, `kv`, `ya`, `patthana`; the
Abhidhamma's Vibhaṅga is `abh-vb`, plain `vb` is the Vinaya's). Empty Paṭṭhāna segments are mostly the many ms
subheadings (`Naārammaṇa`) that BJT and Siam Rath do not print as lines; BJT prints in full what ms abbreviates in
the Kathāvatthu (1.1-2 times the words).
Khandhaka: BJT `vp-mv` + `vp-cv`, VRI `vin02m2` + `vin02m3`, Siam Rath 4-7, aligned as one text; Parivāra: BJT
`vp-pv`, VRI `vin02m4`, Siam Rath 8. Not in the edition (empty there): Siam Rath abbreviates the lineage verses of
`pvr2.1` and kd9 `7.14.17` (pabbājanīya), VRI has no closing verses of `pvr21` (81-87); Siam Rath prints no Pārāyana
verses apart from their Niddesa (`cnd2-4`) and has no Yasavagga (`tha-ap553-563`, which repeats `tha-ap20`, `24`…).
Vinaya: BJT `vp-prj` (pj, ss, ay, np) and `vp-pct` (pc, pd, sk, as and the Bhikkhunīvibhaṅga), VRI `vin01m`, `vin02m1`;
Siam Rath volumes 1-3. The Pātimokkha (Dvemātikāpāḷi) is only in VRI (`vin04t.nrf.xml`, read up to the
Kaṅkhāvitaraṇī commentary); tipitaka.lk and Siam Rath have none. VRI prints the name of each rule
centred before it (`Kāyasaṃsaggasikkhāpadaṃ`; 4 marked up as text, `Uccasaddasikkhāpadaṃ`): a title, which goes to
ms's rule title (`Saṅghādisesa 2. Kāyasaṃsagga`), not to the end of the rule before (`vri_centre_title`). So also
the Apadāna's subheadings in brackets (`(Cintanākāro)`, `(1. Chattānisaṃso)`, tha-ap393, 406) and a one-word section
name (`Lakkhaṇakaṇḍaṃ` ja546, `Nayasaṅkhepo` ne3); a centred line with a full stop is an end line and stays text.
Empty in VRI: the vagga titles of the sekhiyas (`Chapter 1. Parimaṇḍala`), which VRI does not print.
None of the other editions prints the Pātimokkha on its own: tipitaka.lk has no such book (its `anya` texts are the
Visuddhimagga only), nor the 45 volumes of Siam Rath, the 40 of the World Tipiṭaka 2005, or GRETIL's PTS. It is not
made up here from the rules in the Vibhaṅga: a rule can read differently there and in the Pātimokkha (as in the
Mahāsaṅgīti), and the recitation around the rules is in no Vibhaṅga. In `th` the Bhikkhupātimokkha is the Thai one
of Mahāmakuṭarājavidyālaya instead (`--mbu-pm`; collated as `mm`, the viewer names the column Mahāmakuṭa):
`Bhikkhupāṭimokkhapāli`, preface of 18 May 1947, its 2nd printing made to agree with the recitation of Wat
Bovoranives (Dhammayut), from uisp's Hugging Face dataset (a CSV per page). Its Thai font wrote ญ and ฐ without
their lower stroke as `\x90`, `\x80`; Thai words (responses, notes) go by the letters and signs Pali in Thai script
does not use; pages 7-18 (Thai notes on the words to change for each uposatha) and 110-113 (chants after it) are
left out. It prints the preliminaries in prose where ms has verses: they share a few words with ms (`pubbakicca`, `chanda`,
`pārisuddhi`) but are another text, so they go whole into `1.1` (`Stream.body(block=True)`), not cut at those
words over `1.1`-`3.3`; its request to recite is ms `4.1`. It has no questions after the nidāna
(`7.1`-`7.5` empty), its own end lines for the sekhiya groups (`tayo pakiṇṇakā`), and no Bhikkhunīpātimokkha.
Its typos are kept (`sikākhāsājīva`, `kārayamāmena`). A rule it numbers (`15.`) opens the segment after ms's rule
title even where its first words are too unlike ms to anchor (`rule_starts`), and an end line the alignment spread
over ms segments the edition lacks goes whole to ms's end line after them (`nidānuddeso niṭṭhito.` in `7.6`).
palinew.sqlite has no pages 211-220 of volume 1 (end of pj4, from `9.2.2`): those segments are empty in `th`.
Empty Vinaya segments are where an edition abbreviates (`…pe…`, BJT `dutiyampi kho …pe…`) or does not print a line
(Thai `…sikkhāpadaṁ niṭṭhitaṁ.`).
KN: BJT has no Milindapañha; Siam Rath has no Milindapañha, Nettippakaraṇa, Peṭakopadesa (not in its canon).
Apadāna (tha-ap + thi-ap) is one text in all three editions and is aligned as one; Jātaka and Apadāna span two
Siam Rath volumes (27-28, 32-33), read as one text. KN files keep SC's folders (`sutta/kn/iti/vagga1/iti1_…`). Sources of this build: tipitaka.lk `58eed98`, tipitaka-xml `00a2b2b`,
bilara-data `6a395ce`, palinew.sqlite sha256 `62e0b31282b87c2a…`.

Segments with text (whole collections; in brackets the same count for the 4nt `mod` branch columns):

| | BJT | Myanmar | Thai |
|---|---|---|---|
| DN | 98% (94) | 97% (99) | 96% (94) |
| MN | 98% (93) | 99% (96) | 98% (96) |
| SN | 86% (75) | 92% (85) | 84% (71) |
| AN | 89% (81) | 93% (88) | 85% (77) |
| KN | 92% | 95% | 93% |
| Vinaya: Vibhaṅga | 88% | 89% | 87% |
| Vinaya: Pātimokkha | — | 95% | 64% (bhikkhu only, Mahāmakuṭa) |
| Vinaya: Khandhaka | 96% | 99% | 94% |
| Vinaya: Parivāra | 96% | 99% | 95% |
| Abhidhamma: Dhammasaṅgaṇī | 91% | 94% | 92% |
| Abhidhamma: Vibhaṅga | 96% | 98% | 94% |
| Abhidhamma: Dhātukathā | 96% | 96% | 94% |
| Abhidhamma: Puggalapaññatti | 98% | 98% | 97% |
| Abhidhamma: Kathāvatthu | 96% | 97% | 96% |
| Abhidhamma: Yamaka | 92% | 97% | 88% |
| Abhidhamma: Paṭṭhāna | 68% | 86% | 71% |

Empty segments are mostly where the edition itself has no text there (peyyāla, `Paṭhamaṁ.` lines, ms numbers).
BJT prints in full what ms and VRI abbreviate in DN 3, 5-7, 11-13 (the sīla passages): that text stays in the
neighbouring segments.

## Mahāsaṅgīti as printed (`mso`)

The Thai Pātimokkha (Mahāmakuṭa, `th` in `pli-tv-bu-pm`) is an OCR of the book; its misreadings are corrected (`MBU_PM_FIXES`): a lost phinthu (`paṭinissajajeyya` → `paṭinissajjeyya`, `parisudadhā` → `parisuddhā`), ฆ read for ฑ (`piṇghapātaṃ` → `piṇḍapātaṃ`), letters swapped or lost (`barhmacāriṃ`, `selamattaṃ`, `kusasaṃ`), each checked against the rule in the Vibhaṅga and VRI; vowel length and forms the text keeps throughout (`desissāmīti` 15 times, `kavaḷa`, `pāṭimokkha`) are left. 51 segments; variant notes of `mm` 258 → 210.

`ms` is the Mahāsaṅgīti Tipiṭaka Buddhavasse 2500 (World Tipiṭaka, Dhamma Society 2005) as SuttaCentral edited it.
`root/pli/mso` is that edition as printed, from the reconstruction of
[tipitaka2500.github.io](https://github.com/tipitaka2500/tipitaka2500.github.io) (CC0), on the same ids, with its
own spelling (`ṃ`, `saṃgha`), punctuation and headings. `reference/pli/mso` has its paragraph numbers.

```
git clone --depth 1 https://github.com/tipitaka2500/tipitaka2500.github.io
python3 dhammagift/root/build/build_editions.py ... --mso tipitaka2500.github.io/tipitaka --eds mso --out dhammagift
python3 dhammagift/root/build/compare/compare_ms.py bilara-data/root/pli/ms dhammagift/root/pli/mso dhammagift/root/build/compare/ms-orig.tsv
```

What the site adds and the print does not have is left out: the titles of all the sections above, which the site
repeats before every page and paragraph (`Kevaṭṭasutta Bhūtanirodhesakabhikkhuvatthu` before each paragraph of
dn11 68-83); the page order is the site's own `next` links (the parent pages do not link every page; 39P3 3.1.1
Naadhipati, which no link leads to, goes back by its paragraph number). `Namo tassa …` is a heading; the Yamaka's
`»` `«` stay with the question they open. A typo of the reconstruction is corrected (`T2500_FIXES`):
`an1.439-446` `ānāmi` → `jānāmi`. The site leaves out a few Paṭṭhāna passages every other edition has
(`patthana3.3:1.1`, `16.38`): those segments are empty.

Against `ms`, all but a few dozen of its 2 702 748 words are the printed words. What SuttaCentral changed (all in its own edits: `compare/sc-report`, "Where the errors come from"): `ṅ` for the printed
`ṃ` before k, g (`saṃgha` → `saṅgha`, in 8 757 segments); spacing (mostly `ti` after a quotation, SC `bhagavā”ti`,
printed `bhagavā ti`); `ṁ`; punctuation, capitals and its own headings (the printed headings stand inside its text:
`dn34` `dve dhammā`, the Vinaya word glosses). Words that differ: `dn33:1.11.85, 91` SC `idha bhikkhave`, printed
`idhāvuso`; `sn35.19:2.9`, `sn35.20:2.2, 2.8` SC `aparimutto`, printed `parimutto`; `sn22.7:8.2` word order;
`pli-tv-bu-vb-ss13:2.8` SC leaves out `vā`; `pvr5:122.4` SC `ammukhāvinayena` (a typo), printed `sammukhāvinayena`;
`sn48.137-146:1.1`, `sn48.147-158:1.1`, `sn50.67-76:1.1` SC has the English note `on display title of section only`
in the Pali; `snp5.18:1.1` SC prints `Idamavoca bhagavā magadhesu…` there, the print at the head of the Pārāyana
(`snp5.2`); `mn10` the print (as VRI) has the whole exposition of the four truths (`Dukkhasaccaniddesa …`, as in
dn22) after `mn10:44.3`, SC (as BJT, Siam Rath, PTS) has not, and the print ends `Mahāsatipaṭṭhānasuttaṃ`. The
Abhidhamma has no word that differs. The list is `compare/ms-orig.tsv` (headings and numbers of the print included).

## PTS

The Pali Text Society editions as input by the Dhammakaya Foundation, from GRETIL `2_pali` (plain text version;
(C) PTS and Dhammakaya 2015, CC BY-SA 4.0): `root/pli/pts`, and their readings go into the variants (`pts`). The
files stay CC BY-SA 4.0 (`dhammagift/LICENSE.md`). The archive is `gretil/2_pali.zip` on the branch `gretil-pali`.

```
git show origin/gretil-pali:gretil/2_pali.zip > 2_pali.zip && unzip -q 2_pali.zip
python3 dhammagift/root/build/build_editions.py ... --pts 2_pali/1_tipit --eds pts --out dhammagift
```

All of DN, MN, SN, AN, the Vinaya but the Pātimokkha, the Abhidhamma (of the Yamaka and the Paṭṭhāna only the
parts PTS printed), and KN but the Netti and the Peṭakopadesa (not PTS input in GRETIL); Milinda from `2_parcan`.
The Jātaka is printed with its commentary: only its verses are read, which GRETIL sets apart and numbers
(`Ja_I,1.1(=1).1:`), and `phalo ti` is read `phaloti` as ms `phalo”ti`. PTS headings are left out (`SN_1.1,1.1.
Oghaṃ.`, English `CHAPTER I.`): they never fit the ms titles. PTS prints few end lines (`Apaṇṇakajātakaṁ paṭhamaṁ.`):
what the alignment put on one goes to the neighbour it belongs to, the start of the next segment or the end of the
one before, unless it reads as that end line's own ms text (0.8 or more, letters compared; verse numbers aside), and
then a word broken at a line end before it (`Accharā- saṅghāta-vaggo`) comes along. That keeps what PTS does print:
the Apadāna `…ttherassa apadānaṃ samattaṃ`, the saṃyutta ends `Devatā-Samyuttaṃ samattaṃ`, Kathāvatthu
`… ti kathā`, Parivāra `… niṭṭhitaṃ`, and a verse line that ends in `samattā` (snp4.12:4.4 `diṭṭhi hi tesam pi tathā
samattā`, the first case, which `tail_split` had placed and this step had taken back): 577 segments, all read. The PTS apparatus, the footnotes of the annotated version (`*ou.htm`:
the manuscripts' readings, `S1-3 rūpaṃ . . . aniccaṃ`), goes into the variants: `pts_notes.py` matches the annotated
text word by word with `root/pli/pts` and puts each note on the segment of its word (61 900 of 66 900 notes; the rest
stand on titles PTS root leaves out; the 52 000 notes on the Jātaka commentary have no place). MN 1-76, Thera- and Therīgāthā, Khuddakapāṭha, Milinda, Mahāvagga, Cullavagga
and Dhātukathā have no notes in GRETIL.

```
python3 dhammagift/root/build/pts_notes.py 2_pali/1_tipit bilara-data/root/pli/ms/sutta dhammagift/root/pli/pts notes
```

Where the GRETIL input has lost text, the PTS segments are read from the printed edition and kept in
`pts-scan.json`; `build_editions.py` writes them over what it built (`pts_scan()`). The first case: the input jumps
from SN 12.66 para 20 (`vaḍḍhessanti`) into SN 12.68 para 4 (`diṭṭhinijjhānakhantiyā`), so the rest of SN 12.66,
all of SN 12.67 and the start of SN 12.68 were missing (138 segments). They are read by eye from SN II (Feer 1888)
pp. 109-116, scan archive.org/details/in.ernet.dli.2015.281903 (PDF pp. 124-131); footnote marks are left out, the
footnote at SN 12.66:13.10 (`B hitāya ukhāyāti`, the Burmese manuscript against `ahitāya dukkhāyāti`) is in the
variants.

Single words the GRETIL input misreads are corrected from the printed edition too (`pts-scan.json`, `words`: segment,
digital word, printed word, where in the scan); `pts_scan()` replaces each word once and says on stderr when the word is
no longer found. The print is kept as printed, its own misprints too. List and pages: `compare/pts-typos.md`.

## Variant readings

One file per ms file, at SC's place and in SC's form, which the dg.db build mixes with SC's own
`variant-pli-ms`: `dhammagift/variant/pli/ms/sutta/sn/sn35/sn35.19_variant-pli-ms.json`,
`"sn35.19:2.9": "aparimutto → parimutto (bj, cck, sya-all, ms2005, pts)"`. Made by `collate.py` from the editions
on the ms segment ids: `bj` Buddha Jayanti, `cck` Chaṭṭha Saṅgāyana (VRI), `sya-all` Siam Rath (`mm`: the Mahāmakuṭa Pātimokkha in `th`), `ms2005` the Mahāsaṅgīti as
printed, `pts` the Pali Text Society editions (below). Each is compared with ms word by word over a whole sutta (a
word the alignment put next door is no reading). Left out: case, punctuation, spacing, spellings that are no
reading (ṁ/ṃ/m and any nasal before a stop, `evam eva`, `yan ti`, a single for a double consonant as PTS `upekhā`,
-nīya/-niya, by/vy, vīriya/viriya), peyyāla, differences of more than 4 words (abbreviation, a passage in full),
abbreviations (PTS `āp`, `a a maggaṃ`), headings, uddāna labels and number words an edition prints in a line, VRI
marks like `jha`, and readings bilara-data already gives for that edition. Readings spelled apart only by spacing are one
(`idhāvuso (cck, ms2005, pts)`). The project's own readings (`variant_own.json`, from the old site) come first.
About 267 000 readings: bj 95 100, sya-all 86 500, pts 82 100, cck 3 500, ms2005 7. The Paṭṭhāna's
`saṅkhittaṁ` ("abbreviated") is a peyyāla mark.

```
python3 dhammagift/root/build/collate.py bilara-data/root/pli/ms bilara-data/variant/pli/ms dhammagift dhammagift/root/pli/mso notes dhammagift/root/pli/pts
```

The editions' own footnotes (`build_editions.py --notes notes`, outside the repo) go into the same file after the
collation, with the edition and the sources the note names: `varaṇajātakaṁ → varuṇajātakaṁ (bj: machasaṁ, syā)`,
`(cck: sī. pī.)`, `(sya-all: yu.)`; a note naming no source is `(bj note)`; the PTS apparatus as printed, `(pts note)`. About 113 900 (PTS 61 900). Pages and paragraph numbers
are not readings and stay in `reference/pli/<ed>`.

## Viewer

A whole book on one page in English, the four Pali texts side by side with the column heads and the current sutta
kept in view, variant readings by majority of BJT / Myanmar / Thai
(ms is checked against them; differing letters in yellow) and problem marks.

- Online: https://old.dhamma.gift/editions/#sn35.19:2.9 (F1 serves this folder after `git pull`; a segment key or a
  page id after `#`).
- `viewer/index.html` + `viewer/data/` work on any web server as they are: copy the `viewer` folder and open
  `.../viewer/index.html#sn45.1`. (Opened as a file from disk the browser does not let the page read `data/`;
  locally use `python3 -m http.server` in `viewer/`.) Problem marks are kept in that browser;
  "Copy list" in the marks panel copies them as `key<TAB>editions<TAB>note` lines.
- `viewer/page.html` is the source of the page; `viewer/make_page.py` wraps it into `index.html`.
- "Проблемы изданий" (under the header): each edition's known problems and what was done (fixed, reported, left), from `viewer/data/editions.json`, kept by hand from `compare/`.
- Rebuild after a new run: `python3 viewer/make_viewer_data.py dhammagift bilara-data/root/pli/ms/sutta dhammagift/root/build/viewer`
  for the data, `python3 viewer/make_page.py` for `index.html` from `page.html`.
