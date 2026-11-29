# Audit data Fase 1

Dibuat oleh `src/evaluation/audit_fase1.py` pada 2026-11-29. Data pengembangan 2010–2022 saja; berkas uji 2023–2025 tidak dibuka. Ambang dari `persiapan/03-gerbang-go-no-go.md` (disepakati 29 Nov 2026). Sumber kejadian: ekspor manual portal DIBI (jalur B, belum diverifikasi BNPB).

Definisi audit: kejadian berdampak = subtipe Banjir, Banjir Bandang, Banjir dan Tanah Longsor, Banjir Genangan dengan rumah rusak ringan + sedang + berat ≥ 5; digabung per kab/kota menjadi episode bila jaraknya ≤ 7 hari. Banjir Rob dikeluarkan (sensitivitas di bawah).

## Hasil gerbang

| Kriteria | Nilai | Status |
|---|---|---|
| Jumlah kab/kota memenuhi (≥ 5 episode dev) | 100 (ambang ≥ 50) | **lulus** |
| Kab/kota memenuhi per kelompok pulau | Bali-Nusa Tenggara 11, Jawa 42, Kalimantan-Sulawesi 19, Maluku-Papua 3, Sumatra 25 (ambang ≥ 3 tiap kelompok) | **lulus** |
| Episode berdampak data latih (kab/kota memenuhi) | 856 (ambang ≥ 500) | **lulus** |
| Perkiraan episode uji = laju dev × 3 | 198 (ambang ≥ 190) | **lulus** |
| Kelengkapan dampak minimal (≥ 1 kolom dampak > 0) | 89.0% (ambang ≥ 70%) | **lulus** |
| Kestabilan pelaporan: tahun dengan % semua-dampak-0 > 2× median | 4 tahun [2010, 2011, 2012, 2013] (median 8.0%, batas 15.9%; no-go bila > 2) | **gagal** |
| AUC akumulasi 3 hari maks [t−3, t] | 0.779 (ambang ≥ 0.65) | **lulus** |
| Selisih total tahunan vs Buku Data Bencana (±5%) | Buku Data belum diunduh | **belum dinilai** |

## Konsistensi tanggal dan kode

- kolom `tahun` = tahun `dt`: ya
- `dt` di dalam 2010–2022: ya
- `id` unik: ya
- kode kab diawali kode provinsi: ya
- semua kode kab ada di Kemendagri 2025: ya
- satu nama per kode kab: ya

## Isian dampak (kejadian banjir utama, dev)

Jumlah baris kejadian: 12576. `terisi_%` = sel tidak kosong; `bukan_nol_%` = sel > 0.

| Kolom | terisi % | bukan nol % |
|---|---|---|
| `rumah_rusak_ringan` | 100.0 | 11.6 |
| `rumah_rusak_sedang` | 100.0 | 6.0 |
| `rumah_rusak_berat` | 100.0 | 13.7 |
| `rumah_terendam` | 100.0 | 65.0 |
| `meninggal` | 100.0 | 6.4 |
| `hilang` | 100.0 | 1.6 |
| `luka_sakit` | 100.0 | 3.2 |
| `menderita_mengungsi` | 100.0 | 57.2 |
| `pendidikan_rusak` | 100.0 | 5.1 |
| `rumah_ibadat_rusak` | 100.0 | 4.0 |
| `fasyankes_rusak` | 100.0 | 1.5 |
| `kantor_rusak` | 100.0 | 1.5 |
| `jembatan_rusak` | 100.0 | 5.3 |

**Catatan isian:** ekspor portal tidak punya sel kosong; nilai yang tidak dilaporkan tidak bisa dibedakan dari nol. Kriteria lama "isian rumah rusak terisi ≥ 70%" (100.0%) karena itu tidak informatif dan diganti dua kriteria di tabel gerbang (deviasi 29 Nov 2026).

% kejadian banjir dengan semua kolom dampak = 0, per tahun dev:

| Tahun | Kejadian | Semua dampak 0 (%) | Melewati batas |
|---|---|---|---|
| 2010 | 1101 | 36.6 | ya |
| 2011 | 578 | 28.0 | ya |
| 2012 | 593 | 36.6 | ya |
| 2013 | 761 | 17.5 | ya |
| 2014 | 610 | 7.5 |  |
| 2015 | 531 | 10.2 |  |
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
| Bali-Nusa Tenggara | 41 | 11 | 124 |
| Jawa | 119 | 42 | 505 |
| Kalimantan-Sulawesi | 137 | 19 | 304 |
| Maluku-Papua | 63 | 3 | 86 |
| Sumatra | 154 | 25 | 365 |
| **Total** | 514 | 100 | 1384 |

Rincian blok gabungan (deviasi 29 Nov 2026): Kalimantan 56 kab/kota, 0 memenuhi, 43 episode; Sulawesi 81 kab/kota, 19 memenuhi, 261 episode.

Episode berdampak semua kab/kota: 1384 (perkiraan uji dari semua kab/kota: 319). Dengan Banjir Rob: 1413.

## Hujan dan kejadian

AUC utama (semua kab/kota, hari kejadian berdampak vs hari lain): 0.779; 1486 hari positif dari 2437902 kab/kota-hari.

- Hari mulai episode sebagai positif: 0.777 (1383 positif)
- Hanya kab/kota memenuhi: 0.789
- Bali-Nusa Tenggara: 0.869
- Jawa: 0.784
- Kalimantan-Sulawesi: 0.734
- Maluku-Papua: 0.807
- Sumatra: 0.778

Catatan: hari IMERG = 07.00–07.00 WIB, tanggal DIBI = tanggal lokal; jendela [t−3, t] memuat hujan hari t yang sebagian jatuh sesudah kejadian. Hari di sekitar kejadian ikut sebagai negatif (konservatif).

![Hujan di sekitar episode besar](figures/audit_fase1_kejadian_besar.png)

## Kesimpulan otomatis

Ada kriteria yang **gagal**; ikuti urutan perubahan di gerbang (wilayah → definisi dampak → rentang tahun → peril) dan catat di `docs/deviation_log.md`. Keputusan go/no-go final menunggu cek Buku Data Bencana.
