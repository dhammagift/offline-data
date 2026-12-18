# Khmer edition (km): Buddhist Institute Tipiṭaka, Phnom Penh 1929-1969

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
by eye where it is needed (SN 22.104, SN 56.11, MN 141 below); AN 6.63 is still an OCR draft.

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
- OCR of the scans (tesseract with siliconwat/khmer-pali-ocr), not yet read by eye: AN 6.63 (vol. 46). OCR text has
  misread letters and is a first draft: a reading from it is to be checked on the scan before it is quoted.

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
