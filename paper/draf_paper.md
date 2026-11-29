# Mengukur Basis Risk Pemicu Asuransi Parametrik Banjir Tingkat Kabupaten/Kota di Indonesia: Pemicu Sederhana, Model Gabungan, dan Machine Learning

*Draf 1 (30 Nov 2026). Semua angka berasal dari keluaran kode di `outputs/`; sumber tiap angka disebut di kurung siku. Bagian bertanda [TODO] belum ditulis. Tinjauan pustaka hanya kerangka: literatur belum dibaca utuh, jadi tidak ada klaim tentang isi paper lain.*

## Abstrak

Asuransi parametrik membayar otomatis ketika indeks melewati ambang, tetapi pembayaran bisa meleset dari kerugian nyata (basis risk). Kami **mengukur** basis risk pemicu banjir berbasis hujan satelit harian (GPM IMERG Late) di 312 kabupaten/kota Indonesia, memakai kejadian banjir yang memenuhi ambang batas kejadian bencana BNPB sebagai proxy dampak. Empat pemicu dibandingkan pada anggaran bayar yang sama per kabupaten/kota: ambang hujan 3 hari (T1), ambang adaptif menurut musim dan kondisi tanah (T2-B), regresi logistik, dan LightGBM (T3). Desain, metrik, dan selisih terkecil yang berarti (10 poin persen) dikunci sebelum data uji 2023–2025 dibuka. Pada data uji, missed payout rate berkisar 0,807 (T3) sampai 0,832 (T1), jauh lebih baik dari pemicu acak (0,970) tetapi jauh dari batas oracle (0,486). Keunggulan T3 atas T1 sebesar 2,5 poin persen (CI 95% 1,4–3,8) nyata secara statistik tetapi di bawah ambang kepentingan praktis; T2-B tidak berbeda berarti dari T1. Biaya premi per pembayaran yang tepat hampir sama untuk semua pemicu (±5,8 satuan), sedangkan pembayaran tahunan T3 paling tidak stabil. Hasil ini menunjukkan bahwa menambah kerumitan model hanya memberi sedikit perbaikan; sumber utama basis risk kemungkinan ada pada kecocokan antara hujan satelit harian dan pencatatan dampak, bukan pada bentuk aturan pemicu.

## 1. Pendahuluan

- Konteks: skema pembiayaan risiko bencana dan asuransi parametrik di Indonesia [TODO: sumber resmi, dibaca dulu].
- Masalah: basis risk, yaitu pembayaran tanpa kerugian (false payout) dan kerugian tanpa pembayaran (missed payout).
- Pertanyaan riset (rencana analisis butir 1): RQ1 besar basis risk pemicu sederhana; RQ2 apakah model gabungan dan ML menurunkannya pada anggaran sama; RQ3 dampaknya ke premi dan harga dalam transparansi.
- Kontribusi: kerangka pengukuran dengan data publik dan desain terkunci di muka, serta bukti empiris seberapa jauh kerumitan model perlu ditambah. Analisis ini independen, **melengkapi** dan tidak mengklaim lebih baik dari produk resmi mana pun.

## 2. Tinjauan pustaka (kerangka)

[TODO: tulis sesudah membaca naskah lengkap dari `persiapan/04-daftar-pustaka.md`; ambil DOI dari penerbit.]

1. Asuransi indeks dan basis risk: definisi, dekomposisi, dampak pada permintaan.
2. Desain indeks dan pemicu banjir; pilihan data hujan.
3. Machine learning dalam desain indeks.
4. Kinerja GPM IMERG di Indonesia (pesisir, pegunungan, hujan ekstrem).
5. Celah: perbandingan tingkat kerumitan pemicu pada anggaran sama, dengan desain terkunci dan data uji yang dipakai sekali.

## 3. Data dan metode

### 3.1 Data
- **Kejadian**: ekspor manual portal DIBI BNPB per tahun, jenis Banjir (27 kolom) [data/README.md]. Integritas portal diperiksa dengan Buku Data Bencana BNPB; 2 dari 7 tahun yang bisa dicek berselisih > 5% (2014 +6,6%, 2016 +6,3%) dan dikeluarkan sesuai aturan gerbang [outputs/cek_buku_data.md].
- **Hujan**: IMERG Late V07 harian 0,1° (2010–2025) dan Final (sensitivitas), dirata-ratakan per kab/kota dengan bobot fraksi luas × cos lintang [src/features/hujan_kabkota.py].
- **Wilayah**: 514 kab/kota (kode Kemendagri 2025) dipetakan ke poligon geoBoundaries; 6 blok pulau untuk spatial CV [data/processed/kabkota.csv].

### 3.2 Gerbang data dan deviasi
Kriteria go/no-go ditetapkan sebelum data kejadian dilihat. Audit menghasilkan beberapa deviasi yang dicatat lengkap di `docs/deviation_log.md`: (1) 2010–2013 dikeluarkan karena pelaporan dampak tidak stabil (36,6%, 28,0%, 36,6%, 17,5% kejadian tanpa angka dampak, median 8,0%); (2) definisi dampak diganti dari "rumah rusak ≥ 5" ke ambang batas kejadian bencana Juklak BNPB 2023 butir a–c setelah definisi pertama gagal kriteria ukuran sampel; (3) 2014 dan 2016 dikeluarkan karena gagal cek Buku Data. Hasil akhir gerbang: GO [outputs/audit_fase1.md]. Tahun pengembangan: 2015, 2017–2022; tahun uji: 2023–2025.

### 3.3 Target
Episode berdampak: laporan banjir non-Rob, dijumlah per kab/kota-hari, memenuhi meninggal ≥ 1, atau luka + menderita/mengungsi ≥ 50, atau rumah rusak + fasilitas publik rusak ≥ 5; hari berdampak berjarak ≤ 7 hari digabung. Pemicu cocok bila jatuh di [mulai − 3, akhir], satu-satu [docs/analysis_plan.md butir 2–3].

### 3.4 Pemicu yang dibandingkan
- **T1**: bayar bila hujan 3 hari ≥ satu ambang per kab/kota.
- **T2-B**: 6 ambang per kab/kota (musim × tersil hujan 4–30 hari sebelumnya), diturunkan dari regresi logistik kecil dan dibatasi ½×–2× frekuensi T1.
- **Regresi logistik**: 5 fitur, penalti L2.
- **T3**: LightGBM, 14 fitur operasional, monoton untuk fitur hujan, tuning bersarang.
- Pembanding: pemicu acak dan oracle dengan anggaran sama.

### 3.5 Perbandingan adil dan validasi
Anggaran bayar per kab/kota = laju episode dengan kredibilitas Bühlmann; ambang model berbasis skor dari skor out-of-fold; masa jeda 7 hari; batas bayar 3× anggaran. Validasi: leave-one-year-out (7 lipatan) dan leave-one-island-group-out (6 blok); data uji dipakai sekali setelah rencana analisis dikunci (29 Nov 2026).

### 3.6 Metrik dan aturan bukti
Metrik utama missed payout rate (micro); SESOI 10 pp; bootstrap klaster per kab/kota (2.000 ulangan). Mendukung bila CI 95% > 0 dan estimasi ≥ SESOI; tidak berarti bila CI di dalam (−10, +10) pp.

## 4. Hasil

### 4.1 Basis risk di data uji [outputs/hasil_uji.md; Gambar 1]

| Pemicu | Missed payout rate (CI 95%) | False payout share |
|---|---|---|
| T1 hujan 3 hari | 0,832 (0,815–0,849) | 0,777 |
| T2-B ambang adaptif | 0,826 (0,809–0,842) | 0,776 |
| Regresi logistik | 0,822 (0,805–0,838) | 0,777 |
| T3 LightGBM | 0,807 (0,787–0,825) | 0,758 |
| Acak (anggaran sama) | 0,970 | |
| Oracle (anggaran sama) | 0,486 | |

![Gambar 1](../outputs/figures/gambar1_missed_uji.png)

Selisih terhadap T1 (pp, CI 95%): T3 +2,5 (+1,4; +3,8); regresi logistik +1,0 (+0,2; +1,9); T2-B +0,6 (−0,4; +1,6). Ketiganya **tidak berarti** menurut aturan yang dikunci [outputs/tables/hipotesis_uji.csv].

### 4.2 Konsistensi dengan data pengembangan
Pada LOYO data pengembangan pola sama: T1 0,825, T2-B 0,821, regresi logistik 0,820, T3 0,816 [outputs/tables/hasil_loyo_dev.csv]. Spatial CV: T3 0,822, T1 dan regresi logistik 0,841; Bali-Nusa Tenggara satu-satunya blok tempat T1 lebih baik dari T3 [outputs/tables/spasial_dev.csv].

### 4.3 Hipotesis
- H1 (T3 < T1): tidak berarti. H2 (T2-B mencapai sebagian besar penurunan T3): tidak didukung; T2-B mencapai 23% dari penurunan T3. H3 (keunggulan T3 mengecil di wilayah baru dan wilayah jarang kejadian): tidak berarti; keunggulan T3 justru sedikit lebih besar di spatial CV (1,9 pp) daripada LOYO (0,9 pp) [outputs/tables/h3_dev.csv].

### 4.4 Sensitivitas [outputs/sensitivitas_dev.md]
Urutan dan besar selisih stabil di 10 skenario. Missed rate turun paling banyak bila jendela pencocokan dilebarkan ke [mulai − 5, akhir + 1] (T1 0,771), dan hampir setara acak pada definisi ketat (T1 0,948). IMERG Final tidak memperbaiki T1 (0,821 vs 0,825).

### 4.5 Kalibrasi dan penjelasan T3
Setelah kalibrasi isotonik, Brier T3 0,0217 vs 0,0224 untuk prediksi rata-rata tanpa model; PR-AUC OOF 0,085 [outputs/tables/t3_brier.csv]. Fitur terpenting: persentil hujan 3 hari terhadap riwayat kab/kota, hujan 4–30 hari sebelumnya, hujan hari itu [outputs/tables/t3_shap.csv]. Musim hampir tidak berperan.

### 4.6 Premi dan risiko [outputs/pricing.md]

| Pemicu | Bayar/tahun | SD antar tahun | Premi E + 0,1·SD | Premi per bayar tepat |
|---|---|---|---|---|
| T1 | 543 | 120 | 555 | 5,80 |
| T2-B | 560 | 146 | 574 | 5,88 |
| Regresi logistik | 554 | 167 | 571 | 5,78 |
| T3 | 549 | 385 | 588 | 5,83 |

### 4.7 Transparansi
[TODO: skor dua penilai luar tim dan weighted kappa; peta titik missed rate vs skor transparansi (A9).] Ukuran objektif: T1 312 ambang dan 2 klausul; T2-B 1.872 ambang dan 4 klausul; regresi logistik 312 ambang, 16 parameter, 3 klausul; T3 312 ambang dan ±12.500 nilai model yang hanya bisa dirujuk sebagai berkas [outputs/tables/transparansi_objektif.csv].

## 5. Pembahasan

- **Kerumitan model membantu sedikit.** Pada anggaran sama, ML penuh mengurangi episode yang terlewat sekitar 2,5 pp; nyata secara statistik, tetapi kecil dibanding basis risk yang tersisa (±80%) dan dibanding jarak ke oracle (±32 pp).
- **Biaya per pembayaran tepat tidak berubah**, sedangkan T3 menambah ketidakstabilan bayar tahunan (SD 385 vs 120). Untuk anggaran daerah, pemicu sederhana lebih mudah direncanakan.
- **Dari mana basis risk datang.** Melebarkan jendela pencocokan menurunkan missed rate lebih banyak (±5 pp) daripada mengganti model, dan hujan Final tidak lebih baik dari Late. Ini konsisten dengan dugaan bahwa ketidakcocokan tanggal laporan dan resolusi hujan harian rata-rata kab/kota lebih menentukan daripada bentuk aturan; dugaan ini belum diuji langsung.
- **Implikasi perancang skema**: [TODO] perbaiki data dampak dan indeks hujan (resolusi, durasi, pembobotan lokasi rawan) sebelum menambah kerumitan model.
- Perbandingan dengan literatur: [TODO sesudah membaca].

## 6. Keterbatasan

- Proxy dampak (ambang bencana BNPB), bukan kerugian finansial; label lebar, mencakup banjir yang tercatat sebagai bencana resmi.
- DIBI: ekspor portal tanpa verifikasi resmi BNPB; sel tak dilaporkan tercatat 0; tahun dikeluarkan karena pelaporan tidak stabil atau tidak cocok dengan Buku Data; jumlah episode tahun uji (2.524) jauh di atas anggaran dari data pengembangan (±1.641).
- Hujan satelit harian UTC dipasangkan dengan tanggal lokal tanpa geser; kinerja satelit lemah di pesisir dan pegunungan; rata-rata luas kab/kota mengaburkan hujan lokal.
- Data uji dibuka sebelum penilaian transparansi (deviasi tercatat); konfigurasi T3 di spatial CV dan sensitivitas tidak dituning ulang.
- Premi ilustratif dari 7 tahun; ukuran ekor tidak stabil; kab/kota diasumsikan saling bebas di simulasi.
- Parameter produk resmi tidak diketahui; hasil tidak bisa dibandingkan langsung.

## 7. Kesimpulan

[TODO: 1 paragraf, mengikuti 4.1–4.6.]

## Lampiran

- Rencana analisis terkunci: `docs/analysis_plan.md`. Log deviasi: `docs/deviation_log.md`. Log eksperimen (termasuk run gagal): `outputs/log_eksperimen.csv`.
- Pemakaian AI: `docs/catatan-ai.md`.
