# Khmer edition (km): Buddhist Institute Tipiṭaka, Phnom Penh 1929-1969

**Keep in mind: km is a test edition here, and it is not complete.** Only the typed volumes listed below and a few
texts read from the scans are in it; most of SN, MN 101-152, AN 6-11, the Khuddaka Nikāya and part of the
Abhidhamma are not. A segment with no km text means that the volume is not here yet, not that the Khmer edition
lacks the passage. The texts taken from the scans (vol. 33, SN 22.1-102, and the suttas read by eye) were checked
against the scan by one reader, not by two; before a Khmer reading is quoted in print, look at the scan
(5000-years.org, Bedok volumes).

Every volume typed so far is built on the Mahāsaṅgīti lines by `build_editions.py --eds km` (reader `km_stream`,
groups `km_groups`, transliterator `km_translit.py`), like the other editions: the Vinaya (vols. 1-13), DN (14-19),
MN 1-100 (20-25), AN 1-5 (40-45), Dhammasaṅgaṇī, Vibhaṅga, Dhātukathā, Puggalapaññatti (78-83), the whole
Kathāvatthu (84-86) and the Yamaka's first seven books, mūla to anusaya (87-90, `ya1`-`ya7`; citta, dhamma, indriya are
not typed yet), from the 2026-12-12 snapshot, 1668 files. Typed pages missing in that snapshot leave their segments
empty: vol. 85 pp. 2-50 (`kv2.1`-`2.4`), vol. 87 p. 82 (in `ya2.2`). Match with ms 0.90-0.97 by volume; Kathāvatthu
0.947 (17 926/19 619 segments filled); Yamaka 0.83-0.99 by part. The Yamaka's vāras repeat each other nearly word for
word, so its volumes are cut at the edition's own end lines (…vāraṃ niṭṭhitaṃ, …yamakaṃ niṭṭhitaṃ; `km_yamaka`,
`km_cut`) and each part is built on its own ms files: without the cuts the anusayavāra settled in the sānusayavāra file.
Words in = words out for vols. 84-90: 174 400 = 174 400 (page numbers, 4 295 running-head words and the footnote blocks
excluded). check_segments.py: kv 3 breaks / 6 words, ya 1 / 5; the other books unchanged, 75 breaks, 324 words (BJT 60
and 302 on the same books).
The other volumes (SN, MN 101-152, AN 6-11, KN, the rest of the Abhidhamma) are scans only: a text from them is read
by eye where it is needed (SN 22.104, SN 56.11, MN 141, AN 6.63 below).

The reader: page numbers and running heads dropped (a page that opens a sutta has its title on top instead, kept as
the heading); the Khmer and Thai full stops (។, ฯ) are "."; the sign ឹ typed after a ("tasmaឹ") is iṃ; "bv" (for ព្វ)
is bb; paragraph numbers [n] go to reference/. The editors' footnotes ((n) in the text; o. = PTS, ma. = Burmese) are
written as variant notes (`--notes`, kept outside the repo like the other editions' notes).

Source of the Pali, in Khmer script, transliterated to IAST (ṃ as printed):
- typed text: Se Mong Ly's transcription, huggingface.co/datasets/siliconwat/khmer-tipitaka-transcription (CC0), the
  volumes above (DN 22 is vol. 17, pp. 244-304);
- read from the scans by eye, line by line (5000-years.org, Bedok No.028 and No.039): MN 141 (vol. 28, scan pp. 404-428)
  and SN 56.11 (vol. 39, scan pp. 480-494); SN 22.104 (Bedok No.034, vol. 34, scan pp. 8-10, book pp. 3-5, no footnotes;
  the edition has no closing "dutiyaṃ"); read the same way on 2026-12-18 (Trello «km нарезать самые критичные
  сутты»): SN 22.12-22.15 (Bedok No.033, PDF pp. 100-104, paras 39-42), SN 22.29 (No.033, p. 144, paras 64-65),
  SN 22.59 (No.033, pp. 312-322, paras 127-130), SN 14.35 (No.032, p. 146, paras 80-81), SN 35.1, 35.2, 35.4, 35.5
  (No.035, pp. 4-14, paras 1-5), SN 35.19, 35.20 (No.035, pp. 58-60, paras 19-20), SN 35.43-51 (No.035, pp. 128-130,
  paras 46-54; the next para 55 is SN 35.52); PDF page = the Pali (left) page of the scan. DN 22 (typed) was checked against the scan (vol. 17, pp. 570-582) at the
  first truth and its analysis;
- AN 6.63 (Bedok No.046, PDF pp. 524-554, para 63): read from the scan by eye line by line on 2026-12-22, in place of
  the OCR draft that stood here (it had misread letters, lost words and a footnote in the text). The page text as read
  is `build/sources/km_ocr/046/an6.63_pages_read.json`; placed on ms with `km_stream` (1 084 words in = 1 084 out; the
  two footnotes, "aññattha potthakesu byādhipi dukkhoti na dissati" and "ma. so na", are left out). Where it differs
  from ms it is the print: ariyassāvako, phassanirodhā, yantaṃ, -gāminīpaṭipadā as one word, "yato ca kho",
  vedayamāno, -gamaniyā, vohāravepakkāhaṃ, evaṃ saññā pajānāti.
- OCR of the scans checked word by word, 2026-12-22: vol. 33 (Bedok No.033), SN 22.1-22.102, 96 files (the six suttas
  read by eye above are kept as they are). `build/km_ocr/`: each Pāli page cut into lines (`ocr_lines.py`, 400 dpi),
  read by three models (khm-pali-cc0, -b5, khm-pali; `vote2.py`); a word is taken from cc0 unless it is in no printed
  edition and another model's word is; hyphenated line ends joined, running heads and footnotes set apart
  (`removed.tsv`). Placed on ms (`build.py`, `km_stream`), each word is checked against the six editions' words of its
  segment and the next ones (`decide.py`); 174 taken from another model, the 1 671 disputed (6.8%) read on the scan by
  eye (`sheet2.py`, `sheet_readings.tsv`: 752 corrected, 303 hyphenations joined, 164 footnote words set apart, the
  rest as printed or not legible, "?", left as the OCR has them). Sources and records in `build/sources/km_ocr/033/`.
  The volume's last pages (contents, errata) are not taken.
  Polished on 2026-12-22, the same day, so that no line differs from the print:
  - second reading (`sheet3.py`: the whole scan line with the lines above and below; `merge2.py`, `readings2.tsv`,
    `sheet2_*.tsv`): the 316 words the first left "?" or still disputed; the 9 still not legible were read on a larger
    crop (5) or were specks and footnote ends (4, set apart);
  - lines the OCR lost: on 7 pages a faded or close-set line came out as one or two letters (pp. 550, 570, 638, 656,
    666, 684 two lines, 686 four lines); the lines are written in from the scan (`readings.tsv`, `readings2.tsv`);
    `gap.py` lists the segments where km has far fewer words than the other editions: what is left is the print's own
    "pe";
  - footnote lines with some words left in the text (numbers, PTS readings: 32 lines, 53 words) set apart; specks off
    the text block read as letters (12) set apart (`{noise}` in the records);
  - the paragraph numbers the OCR glued to a word or broke ("hoti714]", "[4" "3]", "[739]"): `fixnum.py` by the run of
    the numbers, 62 by eye (`fixnum_by_eye.tsv`); now [1]-[273] run without a gap;
  - third reading (`readings3.tsv`, `sheet3_*.tsv`): the 99 words no edition of SN and MN has (normalised for the
    print's doubled consonants): 63 corrected, the rest as printed (attanīyaṃ, aniccatāhaṃ, gāminīpaṭipadaṃ);
  - words the print hyphenates at a line end left in two (abhi nandati, ariya ssāvako): joined where the other
    editions have the word whole in that segment (`splits.py`, `readings4.tsv`, 82).
  The six suttas read by eye now have the print's spelling too: ariyassāvako, rūpasmiṃpi, viññāṇasmiṃpi,
  atītānāgatappaccuppannaṃ, na yidaṃ (as in all 26 places of the volume), and SN 22.59:6.17 "attā" (the hand reading
  had "attāti"; p. 318). Against them (710 words) 96.6% agree; the rest are the hand reading's "pe" and punctuation
  and the print's own line-end splits there (me so, abhi nandati), which those files do not take. Match with ms 0.931;
  check_segments.py: no break, 9 repeat/peyyāla rows.
  Last pass, the same day: the 22 places (34 words) still unknown to every edition looked at again on the whole scan
  line; 7 were OCR errors and are corrected (avātātapappahatāni, ekadvīhikāya, asekkhañāṇaṃ, palujjeyyuṃ; three "…nirodhaṃ
  gāminīpaṭipadaṃ" that the print has as one word across a line end), one was a stop glued to "ca" (paṭhavī.ca), one a
  segment boundary, the 14 places left are the print's (abhivacanaṃ,
  anaggahito, aniccatāhaṃ, avītavattā, kevalakappa, rūpadhātuyo, sammadevāgārasmā, seyyāhamasmīti, vinibbhujjento,
  vipariṇāmanti, samādhippaṭisallānaṃ, khajjanitherassāyaṃ). The OCR's readings of the full stop "។" as "]", "[",
  ".." or "…" made a stop again (`punct.py`, `punct.tsv`, 108 places). A random check of four whole pages (pp. 128,
  334, 522, 532; about 350 words) against the scan found no wrong word. The differences from ms (`classify.py`):
  1 418 words spelling or writing together (ariyassāvako, saṅkhittena, sārīputto, athakho), 430 the print's "pe",
  about 1 970 another word or words the print has (visaññuttā, vītarāgassa, mantānīputto) or lacks, 14 the words
  above. Match with ms 0.932; words in = words out (pages 25 252, files 25 252 + the volume's 3 title words).
  The other suttas read by eye checked for the same spellings on the scan: SN 35.1, 35.4, 35.43 (No.035, pp. 6, 128)
  and MN 141:28.2 (No.028, p. 424) print ariyassāvako, cakkhusmiṃpi (now so); the print's ma-p "maraṇampi, tampi,
  idampi, yampicchaṃ" (SN 56.11, No.039, p. 482; MN 141, pp. 412-418) is as the files have it.

## The editors' footnotes (o. = the European, PTS, edition; ma. = the Burmese)

SN 56.11 (vol. 39):
- 2.4 etete: ma. ete te.
- 4.2 after maraṇampi dukkhaṃ: o. ettha antare sokaparidevadukkhadomanassupāyāsāpi dukkhāti dissati.
- 4.2 pañcupādānakkhandhā: o. ma. pañcupādānakkhandhāpi.
- 9.1 abhisambuddho: o. ma. abhisambuddhoti.
- 10.3 vimutti: o. cetovimutti.
- 12.1 pavattite ca bhagavatā: o. ma. evaṃ pavattite ca pana bhagavatā.
- 13.1 tena khaṇena: o. ma. tena layena.
- 13.2 atikkammeva devānaṃ: atikkamma devānaṃ.

SN 22.59 (vol. 33), 3.1 vedanā bhikkhave anattā: ma. bhikkhaveti pāṭho na dissati. The other suttas read on
2026-12-18 have no footnotes.

DN 22 (vol. 17), 18.2: o. jātipi dukkhā jarāpi dukkhā byādhipi dukkhā maraṇampi dukkhaṃ sokaparidevadukkhadomanassupāyāsāpi
dukkhā yampicchaṃ na labhati tampi dukkhaṃ saṅkhittena pañcupādānakkhandhā dukkhāti pāṭhakkamo dissati; 18.4 nibbatti:
o. ma. nibbattīti na dissati.

What the edition reads at the first truth: SN 56.11 and Vinaya Mv 1.6 byādhipi / byādhīpi dukkhā (feminine), samudayo,
nirodho (nominative) in DN 22, MN 141, SN 56.11, AN 3.61 and Mv 1.6; MN 141 and DN 22 have no byādhi in the list.


Readings in the suttas read on 2026-12-18 that differ from the Mahāsaṅgīti: SN 35.19:2.9, SN 35.20:2.2 and 2.8 read
parimutto (MS aparimutto; BJT, VRI, Siam Rath, PTS and the older MS also parimutto); SN 14.35 writes na abhinandati
(two words) in the second half and has no āpodhātu there (yo dukkhaṃ na abhinandati... yo tejodhātuṃ...); SN 35.50
abhiññā pariññeyyaṃ (two words); SN 22.13-22.15, 22.29 and 35.43 open with sāvatthiyaṃ. tatra kho. where MS has
Sāvatthinidānaṁ; SN 22.59 and SN 35.1-35.5, 35.19, 35.20, 35.43 keep dukkha as the adjective of the khandhas, the
āyatanas, the dhātus and sabbaṃ as MS does (rūpaṃ dukkhaṃ, rūpā dukkhā, cakkhuṃ dukkhaṃ, sabbaṃ dukkhaṃ, yadaniccaṃ
taṃ dukkhaṃ).

Punctuation is the edition's (. for the Khmer full stop).

The title on a volume's first page (`vinayapiṭake mahāvaggassa paṭhamo bhāgo`, `abhidhammapiṭake kathāvatthu`) is
kept as a heading: it used to be dropped with the running heads (fixed 2026-12-10, 38 volumes, every word of the
pages in our files).
