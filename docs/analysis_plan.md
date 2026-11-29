# Rencana analisis

> **STATUS: DIKUNCI 2026-11-29.** Perubahan sesudah tanggal ini hanya lewat `deviation_log.md`. Butir bertanda "(disetujui tim 29 Nov 2026)" adalah pilihan baru Fase 5 yang disetujui tim sebelum penguncian. Berkas uji dibuka sekali, sesudah semua model final siap, dan tanggal pembukaannya dicatat.

Dikunci: 2026-11-29 Oleh: Rizky dan ____________ (nama rekan tim menyusul; persetujuan disampaikan lewat Rizky)

Ditulis 29 Nov 2026 dari keputusan Fase 0 (A1–A9), hasil gerbang Fase 1 (GO, dengan deviasi di `deviation_log.md`), dan Fase 2–4. Belum ada model yang dilatih; data uji belum dibuka.

1. **Pertanyaan dan hipotesis**; metrik utama tunggal dan selisih terkecil yang berarti:
   - RQ1: seberapa besar basis risk pemicu sederhana (T1) di kab/kota Indonesia? RQ2: apakah T2-B dan T3 menurunkan basis risk pada anggaran bayar yang sama, dan di mana? RQ3: berapa dampaknya ke premi dan ukuran risiko, dan berapa harga dalam transparansi?
   - H1: pada anggaran sama, T3 (LightGBM) punya missed payout rate lebih rendah daripada T1. H2: T2-B mencapai sebagian besar penurunan T3 dengan skor transparansi lebih tinggi. H3: keunggulan T3 atas T1 mengecil atau hilang di validasi antarwilayah (spatial CV) dan di kab/kota dengan kejadian sedikit.
   - **Metrik utama tunggal: missed payout rate** = 1 − ΣTP/ΣN (micro, per episode, A6). **SESOI = 10 poin persen.**
2. **Target**: definisi utama (k, h), dua alternatif, jendela pencocokan: *(diisi 29 Nov 2026, Fase 3; disetujui tim)*
   - **Utama `impact_event`**: hari kab/kota dengan laporan banjir non-Rob yang (dijumlah per kab/kota-hari, Juklak 4c) memenuhi ambang batas kejadian bencana Juklak BNPB 2023 butir a–c: meninggal ≥ 1, atau luka + menderita/mengungsi ≥ 50, atau rumah rusak (R+S+B) + fasilitas publik rusak ≥ 5. Hari memenuhi di kab/kota yang sama dengan jarak ≤ D = 7 hari digabung menjadi satu episode. k = ambang BNPB (tidak dipilih dari data).
   - **Alternatif longgar**: seperti utama, butir c ikut menghitung rumah terendam.
   - **Alternatif ketat**: rumah rusak (R+S+B) ≥ 5.
   - **Jendela pencocokan h**: pemicu di hari s cocok dengan episode bila s ∈ [mulai − 3, akhir]; pencocokan satu-satu (A3). Sensitivitas: [mulai − 5, akhir + 1].
   - Banjir Rob dikeluarkan dari semua definisi; tanpa `impact_level` (payout biner).
   - Keterbatasan: proxy, bukan kerugian finansial; kebiasaan lapor beda antar daerah; tak dilaporkan = 0; tanggal laporan ≠ tanggal banjir; label = "banjir yang memenuhi ambang bencana resmi".
3. **Satuan analisis**: hari/episode, jarak penggabungan, masa jeda, batas bayar per tahun, aturan pencocokan: episode (A3); penggabungan dan masa jeda D = 7 hari (sensitivitas D = 3); batas bayar 3× anggaran tahunan per wilayah (dibulatkan ke atas, minimal 1); pencocokan satu-satu dengan jendela di butir 2. Tahun pengembangan 2015, 2017–2022; episode tidak melintasi batas tahun yang dikeluarkan atau batas dev/uji.
4. **Pembagian data**: tahun uji akhir, skema CV waktu dan ruang di data pengembangan, blok wilayah:
   - Pengembangan: 2015, 2017–2022 (2010–2013 dikeluarkan karena pelaporan tidak stabil; 2014 dan 2016 karena gagal cek Buku Data). **Uji akhir: 2023–2025**, berkas terpisah, dipakai sekali sesudah dokumen ini dikunci (A8).
   - CV waktu utama: **leave-one-year-out (LOYO), 7 lipatan**, di data pengembangan; skor out-of-fold (OOF) dipakai untuk kalibrasi ambang semua model berbasis skor (A4).
   - CV ruang (sekunder, uji transfer, A7): **leave-one-island-group-out, 6 blok** (Sumatra, Jawa, Bali-Nusa Tenggara, Kalimantan, Sulawesi, Maluku-Papua; `src/data/wilayah.py`). Wilayah uji memakai ambang dari sebaran skor/hujan sendiri tanpa label, dikalibrasi ke λ̄ gabungan (Z = 0).
   - Tuning bersarang (disetujui tim 29 Nov 2026): di dalam tiap lipatan luar LOYO, 3 lipatan dalam berbasis blok tahun dari 6 tahun sisa (2 tahun per blok, urutan kronologis).
   - Tidak ada k-fold acak. Wilayah analisis utama: **312 kab/kota memenuhi** (≥ 5 episode utama di pengembangan); sensitivitas: semua 514.
5. **Model dan hiperparameter** beserta rentang:
   - **T1** (disetujui tim 29 Nov 2026): bayar bila `h3` (akumulasi hujan 3 hari IMERG Late, berbobot luas) ≥ ambang τ_r (mm) per kab/kota; ambang dipilih di data pengembangan agar jumlah episode pemicu per tahun = anggaran k_r. Tanpa parameter lain. Sensitivitas indeks: `h1`.
   - **Regresi logistik (referensi)** (disetujui tim 29 Nov 2026): digabung semua kab/kota, fitur `h3`, `h7`, `awal_4_30`, `doy_sin`, `doy_cos` (distandardisasi), penalti L2 dengan C ∈ {0,01; 0,1; 1}; bobot kelas seimbang; tanpa efek tetap kab/kota (perbedaan wilayah masuk lewat τ_r).
   - **T3 LightGBM** (disetujui tim 29 Nov 2026): semua fitur operasional di `outputs/tables/fitur_daftar.csv` (14 fitur, tanpa varian `_final`); **monotone +1** untuk fitur hujan (`h1`, `h3`, `h7`, `h14`, `maks1_7`, `maks3_4`, `awal_4_30`, `api`, `h3_pctl`, `h3_rasio_p99`), 0 untuk musim; `scale_pos_weight` = rasio negatif/positif di lipatan latih. Kisi tuning (8 kombinasi): `num_leaves` ∈ {15, 63}, `learning_rate` ∈ {0,03; 0,1}, `min_child_samples` ∈ {100, 500}; `feature_fraction` 0,8, `bagging_fraction` 0,8, `n_estimators` maks 2000 dengan early stopping 100 ronde di lipatan dalam; kriteria tuning: PR-AUC lipatan dalam. Kalibrasi isotonik dari skor OOF; kurva kalibrasi dan Brier dilaporkan. Penjelasan: SHAP (dan ALE untuk 3 fitur teratas).
   - Model final untuk data uji: refit di semua tahun pengembangan dengan hiperparameter terpilih (mayoritas pilihan lipatan luar; seri → yang lebih sederhana), ambang τ_r dari skor OOF.
   - Benih acak tetap (42); semua percobaan, termasuk yang gagal, dicatat di `outputs/log_eksperimen.csv`.
6. **Varian gabungan** A/B lengkap (rentang ambang dalam satuan yang sama dengan T1):
   - **Cakupan Inti: hanya T2-B** (T2-A tidak dipakai; bila naik ke Diperluas, bayar sebagian 50%, A2).
   - **T2-B ambang adaptif** (disetujui tim 29 Nov 2026): bayar bila `h3` ≥ τ_r(m, a), dengan m = musim (Nov–Apr / Mei–Okt) dan a = kondisi awal (tersil `awal_4_30` kab/kota itu di pengembangan: kering/normal/basah), jadi **6 ambang mm per kab/kota** yang bisa ditulis sebagai tabel kontrak. Ambang diturunkan dari regresi logistik kecil `logit P(E) = β0 + β1·log(1+h3) + β_m + β_a` (digabung semua kab/kota, OOF LOYO): untuk tiap sel (m, a), τ_r(m, a) adalah `h3` yang membuat skor = s_r, lalu **dipotong ke rentang ambang T1 yang dilampaui (1/c)× sampai c× frekuensi T1 kab/kota itu, c = 2** (A1; sensitivitas c = 1,5). s_r dikalibrasi agar jumlah episode pemicu OOF per tahun = k_r (A1, A2).
   - Tidak ada varian ketiga yang ditambahkan sesudah melihat hasil.
7. **Payout**: biner/berjenjang, besaran:
   - **Biner, 1 satuan per episode pemicu.** Masa jeda D = 7 hari: sesudah pemicu, hari pemicu berikutnya di kab/kota yang sama dalam 7 hari tidak membayar. Batas bayar per kab/kota per tahun = ⌈3 × k_r⌉, minimal 1 (A3; sensitivitas tanpa batas).
8. **Anggaran bayar**: expected payout per wilayah per tahun; seragam atau mengikuti laju kejadian; ambang dari skor out-of-fold; aturan wilayah baru:
   - **k_r = λ̂_r** = laju episode utama per tahun di kab/kota r, diestimasi dengan kredibilitas Poisson–Gamma/Bühlmann ke rata-rata gabungan, dari tahun latih di tiap lipatan (A5). Sama untuk semua tingkat (A2).
   - Ambang semua model berbasis skor dari skor OOF (A4). Wilayah tanpa label (spatial CV): Z = 0, k = λ̄ (A5, A7).
   - Sensitivitas: k seragam = λ̄ dengan total anggaran nasional sama.
9. **Pembanding**: acak, oracle, regresi logistik:
   - **Acak**: pemicu acak per kab/kota dengan anggaran sama (1.000 ulangan; missed rate rata-rata dan sebarannya).
   - **Oracle**: pemicu sempurna dengan anggaran sama (membayar episode nyata sampai batas anggaran); batas bawah missed rate yang mungkin.
   - **Regresi logistik**: butir 5. Dilaporkan per wilayah dan gabungan (A5).
10. **Metrik** dan rubrik transparansi (penilai, skala):
   - Utama: missed payout rate (micro). Sekunder: false payout share (FP/(TP+FP)), missed rate macro (rata-rata per kab/kota), PR-AUC dan Brier (model berbasis skor), frekuensi bayar nyata vs anggaran (kontrol), ketersediaan input dalam 7–14 hari.
   - Rinci per kelompok pulau, per musim, dan per tersil λ̂_r.
   - Rubrik transparansi (A9): objektif (jumlah parameter, jumlah klausul kontrak) + 4 butir skala 0–2 (bisa dihitung ulang pihak ketiga dengan data publik; monoton; tiap pembayaran bisa dijelaskan satu kalimat; ambang stabil antar tahun). Dua penilai luar tim, terpisah, dari deskripsi model saja, sebelum hasil uji keluar; skor mentah + weighted kappa. Disajikan sebagai peta titik (missed rate + CI vs skor transparansi), tanpa garis kecocokan.
11. **Pricing**: model frekuensi, prinsip risk loading, tingkat agregasi:
   - Expected payout = burning cost tahunan per kab/kota dan portofolio; model frekuensi Poisson dibandingkan Binomial Negatif (pilih dengan AIC, keduanya dilaporkan).
   - **Risk loading prinsip deviasi standar di tingkat portofolio**: premi = E[S] + α·SD[S] dengan **α = 0,1** (disetujui tim 29 Nov 2026); sensitivitas TVaR 95% − E[S]. Ketidakpastian premi dengan bootstrap tahun. Premi adalah ilustrasi atas data publik, bukan harga pasar.
12. **Eksklusi dan data hilang**:
   - Banjir Rob dikeluarkan. Tahun 2010–2014 dan 2016 dikeluarkan (`deviation_log.md`). Duplikat persis DIBI dibuang; laporan sehari di satu kab/kota digabung (Juklak 4c). Hujan tanpa nilai hilang; DIBI tanpa sel kosong (tak dilaporkan = 0, keterbatasan). Hari UTC IMERG dipasangkan dengan tanggal lokal yang sama.
13. **Sensitivitas dan ablation**:
   - Sensitivitas: definisi dampak longgar/ketat; D = 3; jendela [mulai − 5, akhir + 1]; c = 1,5; anggaran seragam; tanpa batas bayar; hujan IMERG Final; indeks T1 `h1`; semua 514 kab/kota; ekstraksi maksimum sel (bila sempat); prinsip loading TVaR.
   - Ablation T3: lepas kelompok fitur kondisi awal, relatif, musim, satu per satu. Diagnostik tanpa kalibrasi anggaran (bukan perbandingan utama).
14. **Bukti yang mendukung/menolak tiap hipotesis**:
   - Aturan umum (A6): bootstrap klaster per kab/kota di data uji (2.000 ulangan). **Mendukung** bila CI 95% selisih > 0 dan estimasi ≥ SESOI; **tidak berarti** bila CI di dalam (−SESOI, +SESOI); selain itu **tidak meyakinkan**.
   - H1: selisih missed rate T1 − T3.
   - H2 (disetujui tim 29 Nov 2026): mendukung bila T2-B memenuhi aturan umum terhadap T1 **dan** (T1 − T2-B) ≥ 0,5 × (T1 − T3) pada estimasi titik, **dan** skor transparansi T2-B > T3 menurut kedua penilai.
   - H3 (disetujui tim 29 Nov 2026): dinilai di data pengembangan (OOF, karena spatial CV tidak memakai data uji): selisih (T1 − T3) di spatial CV dibandingkan LOYO, dan di tersil λ̂_r terendah dibandingkan tertinggi; mendukung bila selisih keunggulan ≥ SESOI dengan CI bootstrap > 0.
