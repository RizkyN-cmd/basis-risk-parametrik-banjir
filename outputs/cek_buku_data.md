# Cek DIBI vs Buku Data Bencana

Dibuat oleh `src/evaluation/cek_buku_data.py`. Tahun pengembangan saja. Aturan pembandingan ada di docstring skrip (ditetapkan sebelum dihitung).

| Tahun | Buku Data | DIBI | Selisih | DIBI + Rob | Selisih + Rob | Sumber angka buku |
|---|---|---|---|---|---|---|
| 2014 | 559 | 596 | +6.6% | 596 | +6.6% | infografis hlm. v–vi (batang puting beliung 621, tanah longsor 600, banjir 559); angka tanah longsor 600 cocok dengan teks hlm. 2; keyakinan sedang |
| 2015 | 504 | 525 | +4.2% | 525 | +4.2% | teks Bab 1 hlm. 4 ("banjir terjadi sebanyak 504 kali"); infografis menulis 492 |
| 2016 | 775 | 824 | +6.3% | 824 | +6.3% | Tabel jumlah kejadian per jenis, Bab 1 (Banjir dan Tanah Longsor terpisah: 75) |
| 2017 | 979 | 979 | +0.0% | 979 | +0.0% | rincian kejadian, hlm. iii dan Bab 1 |
| 2018 | 871 | 871 | +0.0% | 872 | +0.1% | Tabel 1.1 dan rincian kejadian; teks yang sama juga menyebut "679 kali" |
| 2019 | tidak ada | 784 | – | 784 | – | buku tidak tersedia |
| 2020 | 1518 | 1485 | -2.2% | 1520 | +0.1% | infografis jumlah kejadian per jenis |
| 2021 | tidak ada | 1719 | – | 1795 | – | buku tidak tersedia |
| 2022 | 1531 | 1458 | -4.7% | 1532 | +0.1% | rincian kejadian, Bab 1 |

Tahun dinilai: 7 dari 9; gagal (selisih absolut > 5%): 2 [2014, 2016].
Aturan gerbang: tahun gagal dikeluarkan; > 2 tahun gagal → no-go untuk sumber DIBI. Status: **lulus**.

Catatan: DIBI adalah basis data hidup yang terus diperbarui, sedangkan Buku Data adalah potret saat terbit; selisih kecil wajar. Tahun tanpa buku (2019, 2021) belum dinilai.
