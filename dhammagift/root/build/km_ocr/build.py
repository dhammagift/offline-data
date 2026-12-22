"""Place one OCR'd Khmer volume on ms segments with build_editions.place (as --eds km does for the typed volumes).
usage: build.py PAGES_JSON VOL LAST_PAGE COLL BOOK FIRST LAST OUT_DIR   (suttas BOOK.FIRST .. BOOK.LAST)"""
import sys, json, os, re
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, B)
import build_editions as be
pages, vol, last_page, coll, book, first, last, out = sys.argv[1:9]
MS = '/home/user/src/bilara-data/root/pli/ms/sutta'
be.MS_DIR = MS
cut = os.path.join(out, 'pages.json')
os.makedirs(out, exist_ok=True)
json.dump([x for x in json.load(open(pages)) if x[1] <= int(last_page)], open(cut, 'w'), ensure_ascii=False)
ms = [f for f in be.ms_files(MS, coll, book)
      if int(first) <= int(re.match(rf'{book}\.(\d+)', os.path.basename(f)).group(1)) <= int(last)]
report = []
be.place(be.km_stream(cut, [int(vol)]), ms, 'km', out, f'km{vol}:{book}', report, {book})
print(report[-1] if report else '')
