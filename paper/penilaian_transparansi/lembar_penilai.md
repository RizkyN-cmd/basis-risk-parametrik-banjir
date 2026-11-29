# Lembar penilaian transparansi pemicu asuransi parametrik banjir

Terima kasih sudah bersedia menilai. Isilah sendiri, tanpa berdiskusi dengan penilai lain. Waktu yang dibutuhkan sekitar 20–30 menit. Isi skor di berkas `formulir_skor.xlsx`.

## Konteks singkat

Asuransi parametrik membayar **otomatis** bila sebuah indeks (di sini: hujan dari satelit) melewati ambang yang ditulis di kontrak, tanpa survei kerugian. Pembayaran: **1 satuan per kejadian pemicu** di satu kabupaten/kota. Empat cara menentukan "kapan membayar" dijelaskan di bawah sebagai Model A–D. Urutannya acak dan tidak mencerminkan peringkat apa pun. Anda **tidak** diberi informasi tentang seberapa akurat tiap model; nilailah **hanya transparansinya**: seberapa mudah aturan itu dipahami, diperiksa, dan dikontrakkan.

### Aturan yang sama untuk semua model

- Data hujan: GPM IMERG Late (NASA, terbuka, tersedia ±14 jam setelah hari berakhir), dirata-ratakan per kabupaten/kota menurut luas.
- `h3` = jumlah hujan 3 hari terakhir (hari ini dan dua hari sebelumnya), dalam mm.
- Sesudah sebuah pembayaran, tidak ada pembayaran lagi di kab/kota yang sama selama 7 hari.
- Jumlah pembayaran per kab/kota per tahun dibatasi (paling banyak 3 kali rata-rata tahunan yang direncanakan).
- Semua model dikalibrasi agar **rata-rata jumlah pembayaran per tahun sama** di tiap kab/kota.

## Model A

Bayar bila `h3` di kab/kota itu ≥ ambang dari **tabel 6 ambang** milik kab/kota tersebut. Ambang dipilih menurut:

1. **Musim**: musim hujan (November–April) atau kemarau (Mei–Oktober).
2. **Kondisi tanah sebelumnya**: jumlah hujan 4–30 hari sebelum hari ini, dikelompokkan menjadi kering / normal / basah menurut batas sepertiga dan dua pertiga riwayat kab/kota itu sendiri (batas angka tercantum di kontrak).

Contoh isi kontrak untuk satu kabupaten (angka nyata dari model final, Kabupaten Bandung, dibulatkan):

| | Kering | Normal | Basah |
|---|---|---|---|
| Musim hujan | 90 mm | 90 mm | 64 mm |
| Kemarau | 90 mm | 89 mm | 60 mm |

Ambang dalam tabel diturunkan dari model statistik sederhana (regresi logistik dengan 4 variabel) lalu dibatasi agar tidak terlalu jauh dari ambang tunggal kab/kota itu. Ukuran: 312 kab/kota × 6 ambang = 1.872 angka ambang; 5 koefisien model penurun.

## Model B

Bayar bila `h3` di kab/kota itu ≥ **satu ambang tetap** (mm) milik kab/kota tersebut. Contoh isi kontrak (angka nyata, Kabupaten Bandung, dibulatkan): "Bayar bila hujan 3 hari ≥ 69 mm." Ukuran: 1 angka ambang per kab/kota (312 angka).

## Model C

Setiap hari, sebuah program **machine learning (gradient boosting, LightGBM)** menghitung skor risiko dari 14 variabel hujan dan kalender: hujan 1, 3, 7, dan 14 hari; hujan harian tertinggi 7 hari terakhir; jumlah 3 hari tertinggi dalam 4 hari terakhir; hujan 4–30 hari sebelumnya; indeks hujan sebelumnya dengan peluruhan harian; peringkat hujan 3 hari terhadap riwayat kab/kota itu; rasio hujan 3 hari terhadap nilai sangat tinggi kab/kota itu; bulan; musim; dan posisi hari dalam tahun. Bayar bila skor ≥ ambang skor milik kab/kota tersebut. Skor dibatasi agar tidak turun bila hujan naik (hubungan monoton untuk variabel hujan).

Ukuran: 100 pohon keputusan dengan total 6.200 percabangan dan 6.300 nilai daun, ditambah 312 ambang skor. Model disimpan sebagai berkas komputer; menghitung ulang skor butuh berkas model dan perangkat lunak yang sama.

## Model D

Setiap hari dihitung skor dengan **rumus regresi logistik** dari 5 variabel: hujan 3 hari, hujan 7 hari, hujan 4–30 hari sebelumnya, dan dua variabel posisi hari dalam tahun (sinus dan kosinus). Variabel distandarkan dulu (dikurangi rata-rata, dibagi simpangan baku yang tercantum di kontrak). Bentuk rumus:

skor = 1 / (1 + exp(−(b0 + b1·x1 + … + b5·x5)))

Bayar bila skor ≥ ambang skor milik kab/kota tersebut. Ukuran: 6 koefisien + 10 konstanta standardisasi + 312 ambang skor.

## Butir penilaian (skala 0–2 untuk tiap model)

| Butir | 0 | 1 | 2 |
|---|---|---|---|
| **T1. Dapat dihitung ulang pihak ketiga** dengan data publik | tidak mungkin tanpa bantuan pembuat model | mungkin, tetapi butuh keahlian atau perangkat khusus | mudah, cukup data hujan publik dan kalkulator/spreadsheet |
| **T2. Monoton**: hujan lebih banyak tidak pernah membuat pembayaran lebih kecil kemungkinannya | tidak terjamin | terjamin sebagian / sulit diperiksa | terjamin dan mudah diperiksa |
| **T3. Tiap pembayaran bisa dijelaskan dalam satu kalimat** kepada pemerintah daerah | tidak bisa | bisa, tetapi kalimatnya teknis | bisa dengan kalimat sederhana |
| **T4. Ambang stabil antar tahun** (aturan tidak berubah-ubah bila model diperbarui) | kemungkinan besar berubah banyak | berubah sedikit | praktis tetap |

Nilai butir T4 dari deskripsinya saja (misalnya: apakah aturan berupa angka tetap, atau hasil model yang dilatih ulang). Bila ragu di antara dua skor, pilih yang lebih rendah dan tulis alasannya di kolom catatan.
