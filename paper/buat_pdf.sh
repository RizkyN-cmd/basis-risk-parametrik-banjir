#!/usr/bin/env bash
# Membuat draf_paper.pdf dari draf_paper.md (pandoc + XeLaTeX). Jalankan dari folder paper/.
set -e
JUDUL=$(grep -m1 '^# ' draf_paper.md | sed 's/^# //')
tail -n +2 draf_paper.md > _sementara.md
pandoc _sementara.md -o draf_paper.pdf --pdf-engine=xelatex --resource-path=.:.. \
  --shift-heading-level-by=-1 -M title="$JUDUL" -M date="Draf, 30 November 2026" \
  -V mainfont="Cambria" -V geometry:margin=2.3cm -V fontsize=11pt -V lang=id \
  -V colorlinks=true -V linkcolor=blue -V urlcolor=blue --toc -V toc-title="Daftar isi"
rm _sementara.md
