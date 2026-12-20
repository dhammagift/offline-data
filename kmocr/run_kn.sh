#!/bin/sh
# per volume: find which PDF pages are Pali leaves (from pages 40-49 of a quick 300-dpi pass), then OCR those at 400 dpi with 4 workers
cd /tmp/claude-0/-home-user-offline-data/eaa7c866-0c95-5f6e-bcf5-556a05d50051/scratchpad
for v in 075 076 077; do
  n=$(pdfinfo /home/user/src/kmscan/b$v.pdf | awk '/Pages/{print $2}')
  par=$(python3 kmocr/parity.py $v)
  for w in 0 1 2 3; do
    P=$(python3 -c "print(','.join(str(p) for p in range(1,$n+1) if p%2==$par and (p//2)%4==$w))")
    OMP_THREAD_LIMIT=1 python3 kmocr/ocr_lines.py $v $P w$w &
  done
  wait
  echo "vol $v parity $par done $(date +%T)"
done
