# Pricing ilustratif (Fase 8)

Dibuat oleh `src/pricing/premi.py`. Satuan: payout 1 per episode pemicu; portofolio 312 kab/kota. Dasar harga = pemicu OOF LOYO di tahun pengembangan (7 tahun); data uji hanya pembanding. **Ilustrasi atas data publik, bukan harga pasar.** Dengan 7 tahun, ukuran ekor sangat tidak stabil.

| Model | E[bayar]/tahun | SD antar tahun | Premi E + 0,1·SD (CI bootstrap) | Loading TVaR 95% (simulasi) | Model frekuensi | Bayar tepat/tahun | Premi per bayar tepat | Bayar uji/tahun (tepat) |
|---|---|---|---|---|---|---|---|---|
| T1 hujan 3 hari | 543 | 120 | 555 (472–630) | 49 | Binomial Negatif (r = 41.9) | 96 | 5.80 | 634 (141) |
| Regresi logistik | 554 | 167 | 571 (456–685) | 57 | Binomial Negatif (r = 6.6) | 99 | 5.78 | 674 (150) |
| T2-B ambang adaptif | 560 | 146 | 574 (473–680) | 53 | Binomial Negatif (r = 13.8) | 98 | 5.88 | 654 (146) |
| T3 LightGBM | 549 | 385 | 588 (325–867) | 69 | Binomial Negatif (r = 2.1) | 101 | 5.83 | 671 (163) |

Catatan:
- E[bayar] hampir sama antar model karena semua dikalibrasi ke anggaran yang sama (A2); perbedaan harga yang bermakna ada di **premi per bayar tepat**, yaitu berapa satuan premi yang dibutuhkan untuk satu pembayaran yang mengenai episode berdampak.
- SD simulasi menganggap kab/kota saling bebas, jadi lebih kecil daripada SD empiris yang memuat korelasi hujan antar wilayah; premi utama memakai SD empiris.
- Bayar nyata di tahun uji per tahun lebih tinggi daripada E[bayar] pengembangan (lihat `outputs/hasil_uji.md`).
