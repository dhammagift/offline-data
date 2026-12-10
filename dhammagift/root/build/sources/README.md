# Sources kept in the repo

- `km_pali_pages.json.gz`: the Pali leaves of the Khmer Tipiṭaka (Buddhist Institute, Phnom Penh) as typed by
  Se Mong Ly (Hugging Face siliconwat/khmer-tipitaka-transcription, CC0), transliterated to IAST; a list of
  [volume, page, text], 13 921 pages (the volumes typed by 2026-11-19, vol. 84 included). This is the file
  `build_editions.py --km` reads (`gunzip` it first). The transliteration script that made it is not in the repo:
  a new one must reproduce these pages exactly before it is used for new volumes.
