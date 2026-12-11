# Khmer edition (km): Buddhist Institute Tipiṭaka, Phnom Penh 1929-1969

Every volume typed so far is built on the Mahāsaṅgīti lines by `build_editions.py --eds km` (reader `km_stream`,
groups `km_groups`, transliterator `km_translit.py`), like the other editions: the Vinaya (vols. 1-13), DN (14-19),
MN 1-100 (20-25), AN 1-5 (40-45), Dhammasaṅgaṇī, Vibhaṅga, Dhātukathā, Puggalapaññatti (78-83), and Kathāvatthu
part 1 (vol. 84, Mahāvagga, `kv1.1`-`1.10`; the rest of `kv` is not yet typed), 1399 files (plus 4 separate scan/OCR
files below). Match with ms 0.90-0.97 by volume (vol. 84 `kv1.1`-`1.10`: 0.943, 5114/5200 segments filled, 23 489
words in = 23 489 words out; BJT 0.92-0.97 on the same books); check_segments.py: 75 breaks, 324 words (0 breaks in
vol. 84; BJT 60 and 302 on the same books).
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
  the edition has no closing "dutiyaṃ"). DN 22 (typed) was checked against the scan (vol. 17, pp. 570-582) at the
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

DN 22 (vol. 17), 18.2: o. jātipi dukkhā jarāpi dukkhā byādhipi dukkhā maraṇampi dukkhaṃ sokaparidevadukkhadomanassupāyāsāpi
dukkhā yampicchaṃ na labhati tampi dukkhaṃ saṅkhittena pañcupādānakkhandhā dukkhāti pāṭhakkamo dissati; 18.4 nibbatti:
o. ma. nibbattīti na dissati.

What the edition reads at the first truth: SN 56.11 and Vinaya Mv 1.6 byādhipi / byādhīpi dukkhā (feminine), samudayo,
nirodho (nominative) in DN 22, MN 141, SN 56.11, AN 3.61 and Mv 1.6; MN 141 and DN 22 have no byādhi in the list.


Punctuation is the edition's (. for the Khmer full stop).

The title on a volume's first page (`vinayapiṭake mahāvaggassa paṭhamo bhāgo`, `abhidhammapiṭake kathāvatthu`) is
kept as a heading: it used to be dropped with the running heads (fixed 2026-12-10, 38 volumes, every word of the
pages in our files).
