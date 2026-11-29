# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Konteks

Proyek riset dua orang: mengukur **basis risk** pemicu asuransi parametrik banjir di tingkat kab/kota Indonesia, membandingkan tiga tingkat pemicu pada **anggaran bayar yang sama**: T1 ambang hujan sederhana, T2 gabungan (A pemicu ganda, B ambang adaptif), T3 ML penuh (LightGBM), plus regresi logistik sebagai referensi. Status: gerbang Fase 1 **GO** (29 Nov 2026); tahun pengembangan 2015, 2017–2022, uji 2023–2025; definisi dampak audit = ambang BNPB (lihat `docs/deviation_log.md`). Fase 2 selesai (panel kab/kota × hari); Fase 3 selesai (target di `analysis_plan.md` butir 2–3, `src/data/target.py`, termasuk fungsi `cocokkan`); Fase 4 selesai (`src/features/fitur.py`, daftar di `outputs/tables/fitur_daftar.csv`); berikutnya Fase 5 (lengkapi dan kunci `analysis_plan.md`). Definisi dampak ada di `src/data/dampak.py`, satu sumber untuk semua skrip.

Dokumen internal (tidak di-commit): `RENCANA.md` (rencana lengkap, Fase 0–12), `persiapan/01-analisis-rencana.md` (butir metode A1–A9 yang harus diputuskan, temuan data B1–B9), `persiapan/02-unduhan-manual.md`, `persiapan/03-gerbang-go-no-go.md`, `docs/decisions.md`. Baca dokumen itu sebelum mengerjakan desain atau data.

Aturan induk `PROJECT/CLAUDE.md` tetap berlaku.

## Aturan integritas (mengikat)

- Desain dikunci di `docs/analysis_plan.md` sebelum data uji disentuh; perubahan sesudahnya masuk `docs/deviation_log.md`.
- Data uji akhir (3 tahun lengkap terakhir) disimpan di file terpisah dan hanya dimuat kode bila `docs/analysis_plan.md` sudah bertanggal dan dikunci; tanggal pembukaannya dicatat di `docs/deviation_log.md`. Tahun uji tidak pernah masuk LOYO, spatial CV, tuning, kalibrasi ambang, atau estimasi λ̂.
- Data uji akhir dipakai **sekali**. Tidak ada k-fold acak. Ambang T2/T3 (`tau_r`) dari skor **out-of-fold**, bukan in-sample.
- Maksimal dua varian gabungan. Semua percobaan dicatat, termasuk yang gagal.
- Angka hasil hanya ditulis kalau keluar dari kode. Hasil negatif dilaporkan.
- Jangan menghitung jumlah kejadian per kabupaten, kelengkapan isian, atau hubungan hujan–kejadian sebelum `persiapan/03-gerbang-go-no-go.md` terisi dan disepakati. Sebelum itu yang boleh dilihat hanya struktur file, nama kolom, dan rentang tahun.
- Batas skripsi: proyek ini **tanpa** PIML, kurva kerentanan, loss exceedance berbasis kerugian, atau pricing katastropik penuh.
- Nada tulisan "mengukur" dan "melengkapi". Tidak mengklaim lebih baik dari produk resmi (parameternya tidak diketahui).

## Data

- `data/raw/` tidak diubah. Setiap file baru dicatat di `data/README.md`; unduhan lewat skrip tercatat otomatis di `data/manifest.csv` (path, ukuran, SHA-256, URL).
- `data/raw/*` dan `data/interim/*` di-ignore; `data/processed/` boleh di-commit kalau kecil dan lisensinya mengizinkan.
- **Jangan mengakses dibi.bnpb.go.id secara otomatis** (integritas portal belum bisa diverifikasi). DIBI hanya lewat permintaan resmi BNPB atau ekspor manual oleh orang, disimpan di `data/raw/dibi_manual/`, dan dicek silang dengan Buku Data Bencana serta DesInventar.
- Jangan menulis kredensial di kode. IMERG memakai login NASA Earthdata lewat `earthaccess` (`.netrc`/variabel lingkungan; `.netrc`/`.env` di-ignore).
- Catatan sumber yang memengaruhi kode: XML DesInventar 343 MB, baca dengan `iterparse`; geoBoundaries tanpa kode wilayah (5 poligon bukan kab/kota); kode Kemendagri dari `cahyadsn/wilayah` (SQL, berkas 2016 memakai kutip ganda); CHIRPS bukan pembanding harian independen. Kolom tiap sumber: `docs/data_dictionary.md`.

## Perintah

Python 3.13 (Anaconda `python` di PATH). Jalankan dari akar repo.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pip freeze > requirements-lock.txt   # setelah instalasi pertama berhasil
.venv\Scripts\python src/data/unduh_publik.py batas kode     # data terbuka; kelompok: batas, kode, desinventar, juklak, cpc
.venv\Scripts\python src/data/unduh_imerg.py late 2020-01-01 2020-01-03   # uji 3 hari dulu, periksa, baru semua tahun
.venv\Scripts\python src/data/pisah_dibi.py               # DIBI -> interim dev + uji terkunci (A8)
.venv\Scripts\python src/data/wilayah.py                   # tabel kab/kota, poligon, kelompok pulau
.venv\Scripts\python src/features/hujan_kabkota.py late    # hujan harian per kab/kota (juga: final)
.venv\Scripts\python src/data/panel.py                     # tabel kejadian + panel kab/kota × hari (dev)
.venv\Scripts\python src/data/target.py                    # episode target 3 definisi × D (Fase 3)
.venv\Scripts\python src/features/fitur.py               # fitur hujan tanpa kebocoran (Fase 4)
.venv\Scripts\python src/evaluation/cek_buku_data.py       # cek DIBI vs Buku Data
.venv\Scripts\python src/evaluation/audit_fase1.py         # audit gerbang Fase 1
.venv\Scripts\python -m pytest tests                          # satu tes: pytest tests/test_x.py::nama_tes
```

## Struktur kode

- `src/data/` unduh dan bersihkan. `muat.py` memegang tahun dev/uji dan penjaga data uji: muat DIBI lewat `muat_dibi_dev()`/`muat_dibi_uji()`, jangan baca `data/interim/dibi_uji_TERKUNCI.parquet` langsung. `src/features/` (hujan per kab/kota), `src/models/`, `src/evaluation/`, `src/pricing/` sesuai fase. Skrip menemukan akar repo lewat `Path(__file__).resolve().parents[2]`.
- `notebooks/` diberi nomor per fase (`01_data_audit`, … `09_sensitivity_ablation`); hasil ke `outputs/{tables,figures,models}/`; naskah di `paper/`.
- Kalibrasi pemicu: per wilayah, ambang dipilih agar expected payout per tahun sama dengan anggaran, dari data pengembangan saja (RENCANA Lampiran B, dikoreksi oleh butir A1–A8). Tahun uji akhir tidak pernah masuk CV; LOYO/rolling dan spatial CV hanya di data pengembangan.

## Git

- Jangan commit `RENCANA.md`, `persiapan/`, `docs/decisions.md` (sudah di `.gitignore`; periksa `git status` sebelum commit, hindari `git add .`).
- Jangan push tanpa diminta; repo publik butuh izin teman satu tim.
- Pesan commit `jenis: ringkasan` (`feat`, `fix`, `docs`, `data`, `refactor`, `test`, `chore`).
- Pemakaian AI dicatat di `docs/catatan-ai.md`.
