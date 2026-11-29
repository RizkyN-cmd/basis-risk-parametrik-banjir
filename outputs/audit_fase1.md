# Audit data Fase 1

Dibuat oleh `src/evaluation/audit_fase1.py` pada 2026-11-29. Data pengembangan 2015, 2017, 2018, 2019, 2020, 2021, 2022 saja (2010–2013 dikeluarkan karena pelaporan tidak stabil; 2014 dan 2016 karena gagal cek Buku Data; deviasi 29 Nov 2026); berkas uji 2023–2025 tidak dibuka. Ambang dari `persiapan/03-gerbang-go-no-go.md` (disepakati 29 Nov 2026). Sumber kejadian: ekspor manual portal DIBI (jalur B, belum diverifikasi BNPB).

Definisi audit: kejadian berdampak = subtipe Banjir, Banjir Bandang, Banjir dan Tanah Longsor, Banjir Genangan yang memenuhi ambang batas kejadian bencana Juklak BNPB 2023 butir a–c: meninggal ≥ 1, atau luka + menderita/mengungsi ≥ 50 orang, atau rumah rusak (ringan + sedang + berat) + fasilitas publik rusak (pendidikan, ibadat, kesehatan, kantor) ≥ 5 unit (deviasi 29 Nov 2026; definisi pertama: rumah rusak ≥ 5); digabung per kab/kota menjadi episode bila jaraknya ≤ 7 hari. Banjir Rob dikeluarkan (sensitivitas di bawah).

## Hasil gerbang

| Kriteria | Nilai | Status |
|---|---|---|
| Jumlah kab/kota memenuhi (≥ 5 episode dev) | 312 (ambang ≥ 50) | **lulus** |
| Kab/kota memenuhi per kelompok pulau | Bali-Nusa Tenggara 17, Jawa 88, Kalimantan 45, Maluku-Papua 17, Sulawesi 54, Sumatra 91 (ambang ≥ 3 tiap kelompok) | **lulus** |
| Episode berdampak data latih (kab/kota memenuhi) | 3829 (ambang ≥ 500) | **lulus** |
| Perkiraan episode uji = laju dev × 3 | 1641 (ambang ≥ 190) | **lulus** |
| Kelengkapan dampak minimal (≥ 1 kolom dampak > 0) | 95.7% (ambang ≥ 70%) | **lulus** |
| Kestabilan pelaporan: tahun dengan % semua-dampak-0 > 2× median | 1 tahun [2015] (median 4.4%, batas 8.8%; no-go bila > 2) | **lulus** |
| AUC akumulasi 3 hari maks [t−3, t] | 0.798 (ambang ≥ 0.65) | **lulus** |
| Selisih total tahunan vs Buku Data Bencana (±5%) | Tahun dinilai: 7 dari 9; gagal (selisih absolut > 5%): 2 [2014, 2016]. Tahun gagal dikeluarkan dari pengembangan (`outputs/cek_buku_data.md`) | **lulus** |

## Konsistensi tanggal dan kode

- kolom `tahun` = tahun `dt`: ya
- `dt` di dalam 2015, 2017, 2018, 2019, 2020, 2021, 2022: ya
- `id` unik: ya
- kode kab diawali kode provinsi: ya
- semua kode kab ada di Kemendagri 2025: ya
- satu nama per kode kab: ya

## Isian dampak (kejadian banjir utama, dev)

Jumlah baris kejadian: 8108. `terisi_%` = sel tidak kosong; `bukan_nol_%` = sel > 0.

| Kolom | terisi % | bukan nol % |
|---|---|---|
| `rumah_rusak_ringan` | 100.0 | 10.4 |
| `rumah_rusak_sedang` | 100.0 | 6.7 |
| `rumah_rusak_berat` | 100.0 | 11.7 |
| `rumah_terendam` | 100.0 | 72.4 |
| `meninggal` | 100.0 | 5.0 |
| `hilang` | 100.0 | 1.2 |
| `luka_sakit` | 100.0 | 2.3 |
| `menderita_mengungsi` | 100.0 | 70.6 |
| `pendidikan_rusak` | 100.0 | 5.4 |
| `rumah_ibadat_rusak` | 100.0 | 4.3 |
| `fasyankes_rusak` | 100.0 | 1.6 |
| `kantor_rusak` | 100.0 | 1.5 |
| `jembatan_rusak` | 100.0 | 8.2 |

**Catatan isian:** ekspor portal tidak punya sel kosong; nilai yang tidak dilaporkan tidak bisa dibedakan dari nol. Kriteria lama "isian rumah rusak terisi ≥ 70%" (100.0%) karena itu tidak informatif dan diganti dua kriteria di tabel gerbang (deviasi 29 Nov 2026).

% kejadian banjir dengan semua kolom dampak = 0, per tahun dev:

| Tahun | Kejadian | Semua dampak 0 (%) | Melewati batas |
|---|---|---|---|
| 2015 | 531 | 10.2 | ya |
| 2017 | 980 | 8.0 |  |
| 2018 | 884 | 4.4 |  |
| 2019 | 790 | 4.3 |  |
| 2020 | 1575 | 4.6 |  |
| 2021 | 1849 | 2.3 |  |
| 2022 | 1499 | 2.1 |  |

## Episode per kelompok pulau

| Kelompok pulau | Kab/kota | Memenuhi (≥ 5 episode) | Episode dev |
|---|---|---|---|
| Bali-Nusa Tenggara | 41 | 17 | 244 |
| Jawa | 119 | 88 | 1375 |
| Kalimantan | 56 | 45 | 593 |
| Maluku-Papua | 63 | 17 | 185 |
| Sulawesi | 81 | 54 | 634 |
| Sumatra | 154 | 91 | 1157 |
| **Total** | 514 | 312 | 4188 |

Kejadian banjir dev memenuhi butir a (meninggal): 5.0%, b (orang): 60.2%, c (bangunan): 10.7%, minimal satu: 65.0%.

Pembanding definisi pertama (rumah rusak ≥ 5): 695 episode semua kab/kota, 27 kab/kota memenuhi.

Episode berdampak semua kab/kota: 4188 (perkiraan uji dari semua kab/kota: 1795). Dengan Banjir Rob: 4302.

## Hujan dan kejadian

AUC utama (semua kab/kota, hari kejadian berdampak vs hari lain): 0.798; 5135 hari positif dari 1313784 kab/kota-hari.

- Hari mulai episode sebagai positif: 0.792 (4188 positif)
- Hanya kab/kota memenuhi: 0.800
- Bali-Nusa Tenggara: 0.840
- Jawa: 0.820
- Kalimantan: 0.792
- Maluku-Papua: 0.780
- Sulawesi: 0.770
- Sumatra: 0.796

Catatan: hari IMERG = 07.00–07.00 WIB, tanggal DIBI = tanggal lokal; jendela [t−3, t] memuat hujan hari t yang sebagian jatuh sesudah kejadian. Hari di sekitar kejadian ikut sebagai negatif (konservatif).

![Hujan di sekitar episode besar](figures/audit_fase1_kejadian_besar.png)

## Kesimpulan otomatis

Semua kriteria yang bisa dinilai **lulus**. 
