"""ru_other: the pure Russian translations, kept as SuttaCentral publishes them.

ru_other holds other translators' Russian translations exactly as they are (SV, Narin-Evmenenko, Khantibalo), so
that the pure text can always be read beside the project's edited one. The edited translations live in ru/
(ru-o, sv+edited+o) and are never touched here. This copies SuttaCentral's current files over ru_other, whole and
byte for byte (headings 0.x included): a file SC changed is replaced, a file SC added is added; a file ru_other has
and SC does not is left as it is (nothing is deleted).

usage: sync_ru_other.py SC_TRANSLATION_RU RU_OTHER [--dry-run]
  SC_TRANSLATION_RU  sc-data/sc_bilara_data/translation/ru
  RU_OTHER           offline-data/dhammagift/translation/ru_other
Prints one line per file changed or added and a summary; exit code 0 either way.
Run weekly by .github/workflows/sync-ru-other.yml (owner 2026-12-09: «чистые это чистые»).
"""
import glob
import json
import os
import sys

PURE = ['sv', 'narinyanievmenenko', 'khantibalo']  # translators whose pure text ru_other keeps

sc_dir, out_dir = sys.argv[1], sys.argv[2]
dry = '--dry-run' in sys.argv

have = {}
for f in glob.glob(os.path.join(out_dir, '**', '*.json'), recursive=True):
    have.setdefault(os.path.basename(f), []).append(f)

changed, added, lines = [], [], 0
for tr in PURE:
    root = os.path.join(sc_dir, tr)
    for src in sorted(glob.glob(os.path.join(root, '**', '*.json'), recursive=True)):
        name = os.path.basename(src)
        if not name.endswith(f'_translation-ru-{tr}.json'):
            continue
        new = open(src, 'rb').read()
        try:
            json.loads(new)
        except ValueError:
            print(f'SKIP {name}: not valid JSON on SC')
            continue
        targets = have.get(name) or [os.path.join(out_dir, os.path.relpath(src, root))]
        for dst in targets:
            old = open(dst, 'rb').read() if os.path.exists(dst) else None
            if old == new:
                continue
            if old is None:
                added.append(os.path.relpath(dst, out_dir))
                print(f'added   {os.path.relpath(dst, out_dir)}')
            else:
                a, b = json.loads(old), json.loads(new)
                n = sum(1 for k in set(a) | set(b) if (a.get(k) or '').strip() != (b.get(k) or '').strip())
                lines += n
                changed.append(os.path.relpath(dst, out_dir))
                print(f'changed {os.path.relpath(dst, out_dir)} ({n} lines)')
            if not dry:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with open(dst, 'wb') as fh:
                    fh.write(new)

print(f'# {len(changed)} files changed ({lines} lines), {len(added)} added' + (' (dry run)' if dry else ''))
