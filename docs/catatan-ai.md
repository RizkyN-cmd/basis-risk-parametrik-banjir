# Catatan pemakaian AI

Isi saat AI dipakai, lalu ringkas menjadi bagian "Pemakaian AI" di README.

| Bagian proyek | Alat | Dipakai untuk | Yang saya periksa sendiri |
|---|---|---|---|
| *(mis. skrip pembersihan data)* | *(mis. Claude)* | *(mis. menulis kerangka fungsi)* | *(mis. hasil dicocokkan dengan hitungan manual 5 baris)* |
| `CLAUDE.md`, `git init`, `.venv` (28 Nov 2026) | Claude Code (Opus) | menulis aturan kerja untuk AI dari `persiapan/05-prompt-sesi-baru.md`, memeriksa file yang di-ignore, memasang dependensi | *(isi sendiri)* |
| `src/data/{muat,pisah_dibi,wilayah}.py`, `src/features/hujan_kabkota.py`, `tests/test_data.py` (29 Nov 2026) | Claude Code (Opus) | menulis seluruh kode pemisahan DIBI dev/uji + penjaga A8, tabel kab/kota (alias nama, kelompok pulau), dan agregasi hujan IMERG berbobot luas | Claude: titik berat bobot vs pusat poligon (selisih ≤ 0,03°), total hujan tahunan masuk akal, 8 tes lulus. *(penulis: isi pemeriksaan sendiri)* |
| `src/evaluation/audit_fase1.py`, `outputs/audit_fase1.md` (29 Nov 2026) | Claude Code (Opus) | menulis skrip audit gerbang Fase 1 (episode, kelengkapan isian, AUC hujan–kejadian, plot) dengan ambang disalin dari gerbang yang sudah disepakati; data uji tidak dibuka | Claude: konsistensi tanggal/kode, plot enam episode besar cocok dengan kejadian yang dikenal (Kalsel Jan 2021, Seroja Apr 2021). *(penulis: isi pemeriksaan sendiri)* |
| `src/evaluation/audit_fase1.py` revisi (29 Nov 2026) | Claude Code (Opus) | mengusulkan dan menerapkan deviasi gerbang (blok Kalimantan-Sulawesi, kriteria isian pengganti, tahun dev 2014–2022, definisi dampak = ambang BNPB) setelah disetujui tim; tiap deviasi dicatat di `deviation_log.md` | ambang BNPB dicek ke Juklak hlm. 7–8; berkas uji tidak berubah (SHA-256 sama). *(penulis: isi pemeriksaan sendiri)* |
| `src/data/{dampak,panel}.py` (29 Nov 2026) | Claude Code (Opus) | memisahkan definisi dampak BNPB ke satu modul, membangun tabel kejadian bersih dan panel kab/kota × hari, aturan duplikat dan UTC | panel diperiksa otomatis (hari lengkap, kunci unik, semua laporan masuk panel), laporan audit identik setelah refaktor, 12 tes lulus. *(penulis: isi pemeriksaan sendiri)* |
| `src/data/target.py`, `tests/test_target.py` (29 Nov 2026) | Claude Code (Opus) | mengusulkan definisi target (disetujui tim) dan menulis pembentukan episode serta pencocokan satu-satu | 5 tes khusus untuk batas jendela, gabung D, dan satu-satu; 17 tes lulus. *(penulis: isi pemeriksaan sendiri)* |
| `src/features/fitur.py`, `tests/test_fitur.py` (29 Nov 2026) | Claude Code (Opus) | menulis fitur hujan, uji kebocoran masa depan, tabel korelasi dan stabilitas | tes mengubah hujan sesudah t dan memastikan fitur hari t tidak berubah; 20 tes lulus. *(penulis: isi pemeriksaan sendiri)* |
| `src/models/{kerangka,loyo,t3_lgbm}.py`, `tests/test_kerangka.py` (29 Nov 2026) | Claude Code (Opus) | menulis kerangka anggaran/pemicu/kalibrasi, evaluasi LOYO (T1, regresi logistik, T2-B, acak, oracle), dan T3 LightGBM bersarang sesuai analysis_plan terkunci | 5 tes kerangka (jeda, batas bayar, kredibilitas, kalibrasi); jumlah bayar mendekati jumlah episode (kalibrasi anggaran bekerja). *(penulis: isi pemeriksaan sendiri)* |
| `src/models/{spasial,sensitivitas,t3_jelaskan,uji_akhir}.py` (29 Nov 2026) | Claude Code (Opus) | spatial CV + H3, 10 uji sensitivitas, kalibrasi isotonik + SHAP, model final dan evaluasi uji akhir | uji kering pada tahun dev 2022 sebelum membuka data uji; pembentukan episode ulang dicek sama persis dengan Fase 3; SHA-256 berkas uji dicek saat dibuka. *(penulis: isi pemeriksaan sendiri)* |
| `src/pricing/premi.py` (29 Nov 2026) | Claude Code (Opus) | pricing ilustratif: burning cost, Poisson vs Binomial Negatif, loading SD α = 0,1, TVaR 95%, bootstrap tahun | dasar harga dari pemicu OOF dev, bukan data uji. *(penulis: isi pemeriksaan sendiri)* |
| `paper/draf_paper.md`, `src/evaluation/gambar_paper.py` (30 Nov 2026) | Claude Code (Opus) | menulis draf 1 paper dari keluaran kode; tinjauan pustaka hanya kerangka (literatur belum dibaca) | tiap angka di draf dicocokkan dengan tabel keluaran yang dirujuk. *(penulis: tulis ulang dengan kata sendiri dan periksa)* |
| `paper/draf_paper.md` tinjauan pustaka, `paper/draf_paper.pdf` (30 Nov 2026) | Claude Code (Opus) + Consensus | mencari 29 rujukan lewat Consensus dan menulis tinjauan pustaka hanya dari abstrak; membuat PDF dengan pandoc | kutipan di teks dicocokkan dengan daftar pustaka; naskah lengkap dan DOI belum dicek. *(penulis: baca naskah asli sebelum menyitasi)* |

## Contoh pernyataan untuk README

> AI dipakai untuk merapikan struktur kode dan memeriksa tata bahasa README. Pemilihan model, interpretasi hasil, dan kesimpulan dikerjakan dan diperiksa penulis.

Tulis sesuai kenyataan. Kalau AI menulis sebagian besar kode, katakan begitu dan jelaskan apa yang kamu verifikasi.
