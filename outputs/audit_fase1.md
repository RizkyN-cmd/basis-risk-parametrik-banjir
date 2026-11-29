# Audit data Fase 1

Dibuat oleh `src/evaluation/audit_fase1.py` pada 2026-11-29. Data pengembangan 2014–2022 saja (2010–2013 dikeluarkan, deviasi 29 Nov 2026); berkas uji 2023–2025 tidak dibuka. Ambang dari `persiapan/03-gerbang-go-no-go.md` (disepakati 29 Nov 2026). Sumber kejadian: ekspor manual portal DIBI (jalur B, belum diverifikasi BNPB).

Definisi audit: kejadian berdampak = subtipe Banjir, Banjir Bandang, Banjir dan Tanah Longsor, Banjir Genangan yang memenuhi ambang batas kejadian bencana Juklak BNPB 2023 butir a–c: meninggal ≥ 1, atau luka + menderita/mengungsi ≥ 50 orang, atau rumah rusak (ringan + sedang + berat) + fasilitas publik rusak (pendidikan, ibadat, kesehatan, kantor) ≥ 5 unit (deviasi 29 Nov 2026; definisi pertama: rumah rusak ≥ 5); digabung per kab/kota menjadi episode bila jaraknya ≤ 7 hari. Banjir Rob dikeluarkan (sensitivitas di bawah).

## Hasil gerbang

| Kriteria | Nilai | Status |
|---|---|---|
| Jumlah kab/kota memenuhi (≥ 5 episode dev) | 332 (ambang ≥ 50) | **lulus** |
| Kab/kota memenuhi per kelompok pulau | Bali-Nusa Tenggara 18, Jawa 94, Kalimantan-Sulawesi 101, Maluku-Papua 18, Sumatra 101 (ambang ≥ 3 tiap kelompok) | **lulus** |
| Episode berdampak data latih (kab/kota memenuhi) | 4529 (ambang ≥ 500) | **lulus** |
| Perkiraan episode uji = laju dev × 3 | 1510 (ambang ≥ 190) | **lulus** |
| Kelengkapan dampak minimal (≥ 1 kolom dampak > 0) | 95.1% (ambang ≥ 70%) | **lulus** |
| Kestabilan pelaporan: tahun dengan % semua-dampak-0 > 2× median | 1 tahun [2015] (median 4.6%, batas 9.3%; no-go bila > 2) | **lulus** |
| AUC akumulasi 3 hari maks [t−3, t] | 0.800 (ambang ≥ 0.65) | **lulus** |
| Selisih total tahunan vs Buku Data Bencana (±5%) | Buku Data belum diunduh | **belum dinilai** |

## Konsistensi tanggal dan kode

- kolom `tahun` = tahun `dt`: ya
- `dt` di dalam 2014–2022: ya
- `id` unik: ya
- kode kab diawali kode provinsi: ya
- semua kode kab ada di Kemendagri 2025: ya
- satu nama per kode kab: ya

## Isian dampak (kejadian banjir utama, dev)

Jumlah baris kejadian: 9543. `terisi_%` = sel tidak kosong; `bukan_nol_%` = sel > 0.

| Kolom | terisi % | bukan nol % |
|---|---|---|
| `rumah_rusak_ringan` | 100.0 | 10.4 |
| `rumah_rusak_sedang` | 100.0 | 6.7 |
| `rumah_rusak_berat` | 100.0 | 12.6 |
| `rumah_terendam` | 100.0 | 70.8 |
| `meninggal` | 100.0 | 5.4 |
| `hilang` | 100.0 | 1.3 |
| `luka_sakit` | 100.0 | 2.5 |
| `menderita_mengungsi` | 100.0 | 67.3 |
| `pendidikan_rusak` | 100.0 | 5.5 |
| `rumah_ibadat_rusak` | 100.0 | 4.4 |
| `fasyankes_rusak` | 100.0 | 1.6 |
| `kantor_rusak` | 100.0 | 1.5 |
| `jembatan_rusak` | 100.0 | 7.0 |

**Catatan isian:** ekspor portal tidak punya sel kosong; nilai yang tidak dilaporkan tidak bisa dibedakan dari nol. Kriteria lama "isian rumah rusak terisi ≥ 70%" (100.0%) karena itu tidak informatif dan diganti dua kriteria di tabel gerbang (deviasi 29 Nov 2026).

% kejadian banjir dengan semua kolom dampak = 0, per tahun dev:

| Tahun | Kejadian | Semua dampak 0 (%) | Melewati batas |
|---|---|---|---|
| 2014 | 610 | 7.5 |  |
| 2015 | 531 | 10.2 | ya |
| 2016 | 825 | 8.8 |  |
| 2017 | 980 | 8.0 |  |
| 2018 | 884 | 4.4 |  |
| 2019 | 790 | 4.3 |  |
| 2020 | 1575 | 4.6 |  |
| 2021 | 1849 | 2.3 |  |
| 2022 | 1499 | 2.1 |  |

## Episode per kelompok pulau

| Kelompok pulau | Kab/kota | Memenuhi (≥ 5 episode) | Episode dev |
|---|---|---|---|
| Bali-Nusa Tenggara | 41 | 18 | 268 |
| Jawa | 119 | 94 | 1701 |
| Kalimantan-Sulawesi | 137 | 101 | 1333 |
| Maluku-Papua | 63 | 18 | 200 |
| Sumatra | 154 | 101 | 1347 |
| **Total** | 514 | 332 | 4849 |

Rincian blok gabungan (deviasi 29 Nov 2026): Kalimantan 56 kab/kota, 46 memenuhi, 638 episode; Sulawesi 81 kab/kota, 55 memenuhi, 695 episode.

Kejadian banjir dev memenuhi butir a (meninggal): 5.4%, b (orang): 57.7%, c (bangunan): 11.4%, minimal satu: 63.4%.

Pembanding definisi pertama (rumah rusak ≥ 5): 879 episode semua kab/kota, 46 kab/kota memenuhi.

Episode berdampak semua kab/kota: 4849 (perkiraan uji dari semua kab/kota: 1616). Dengan Banjir Rob: 4963.

## Hujan dan kejadian

AUC utama (semua kab/kota, hari kejadian berdampak vs hari lain): 0.800; 5917 hari positif dari 1689518 kab/kota-hari.

- Hari mulai episode sebagai positif: 0.795 (4849 positif)
- Hanya kab/kota memenuhi: 0.803
- Bali-Nusa Tenggara: 0.843
- Jawa: 0.813
- Kalimantan-Sulawesi: 0.789
- Maluku-Papua: 0.780
- Sumatra: 0.798

Catatan: hari IMERG = 07.00–07.00 WIB, tanggal DIBI = tanggal lokal; jendela [t−3, t] memuat hujan hari t yang sebagian jatuh sesudah kejadian. Hari di sekitar kejadian ikut sebagai negatif (konservatif).

![Hujan di sekitar episode besar](figures/audit_fase1_kejadian_besar.png)

## Kesimpulan otomatis

Semua kriteria yang bisa dinilai **lulus**. Keputusan go/no-go final menunggu cek Buku Data Bencana.
