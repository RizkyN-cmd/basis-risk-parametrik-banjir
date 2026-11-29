# Hasil data uji akhir 2023–2025

Dibuat oleh `src/models/uji_akhir.py --uji` pada 29 Nov 2026; data uji dibuka sekali (SHA-256 berkas sama dengan saat dibuat: `abf59570…8780d`). Model final dilatih di tahun pengembangan 2015, 2017–2022 sesuai `docs/analysis_plan.md` (dikunci 2026-11-29). 312 kab/kota, 2.524 episode berdampak (definisi utama). Deviasi: data uji dibuka sebelum penilai transparansi memberi skor (`docs/deviation_log.md`).

## Basis risk (anggaran bayar sama)

| Model | Episode | Terbayar (TP) | Bayar salah (FP) | Total bayar | Missed payout rate | False payout share |
|---|---|---|---|---|---|---|
| T1 hujan 3 hari | 2524 | 424 | 1477 | 1901 | 0.832 | 0.777 |
| Regresi logistik | 2524 | 450 | 1572 | 2022 | 0.822 | 0.777 |
| T3 LightGBM | 2524 | 488 | 1525 | 2013 | 0.807 | 0.758 |
| T2-B ambang adaptif | 2524 | 439 | 1522 | 1961 | 0.826 | 0.776 |
| Acak | 2524 | | | | 0.970 | |
| Oracle | 2524 | | | | 0.486 | |

## Hipotesis (bootstrap klaster per kab/kota, 2.000 ulangan, SESOI 10 pp)

| Perbandingan | Selisih missed (pp) | CI 95% | Status aturan A6 |
|---|---|---|---|
| T1 − T3 | +2.5 | [+1.4; +3.8] | tidak berarti |
| T1 − T2-B | +0.6 | [-0.4; +1.6] | tidak berarti |
| T1 − regresi logistik | +1.0 | [+0.2; +1.9] | tidak berarti |

## Kesimpulan menurut aturan yang dikunci

- **H1 (T3 lebih rendah missed rate daripada T1): tidak berarti.** T3 lebih baik 2.5 pp dan CI-nya di atas nol, tetapi seluruh CI di bawah SESOI 10 pp, jadi menurut aturan A6 perbedaannya tidak berarti secara praktis.
- **H2 (T2-B mencapai sebagian besar penurunan T3): tidak didukung.** T2-B vs T1 tidak berarti (+0.6 pp) dan hanya mencapai 23% dari penurunan T3 (syarat ≥ 50%). Bagian transparansi H2 menunggu skor penilai.
- **H3 (dinilai di data pengembangan): tidak berarti** (`outputs/tables/h3_dev.csv`).
- Semua pemicu jauh lebih baik dari acak (missed 0,970) dan jauh dari oracle (0,486). Basis risk pemicu berbasis hujan harian satelit di tingkat kab/kota tetap tinggi: sekitar 4 dari 5 episode berdampak tidak terbayar.
- Jumlah episode di tahun uji (2.524) jauh di atas anggaran harapan dari data pengembangan (±1.641); kemungkinan karena jumlah laporan DIBI naik di tahun-tahun terakhir (belum diperiksa lebih jauh); jumlah bayar juga di atas anggaran (1.901–2.022).
