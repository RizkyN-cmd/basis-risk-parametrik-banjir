# Audit data Fase 1

Dibuat oleh `src/evaluation/audit_fase1.py` pada 2026-11-29. Data pengembangan 2014–2022 saja (2010–2013 dikeluarkan, deviasi 29 Nov 2026); berkas uji 2023–2025 tidak dibuka. Ambang dari `persiapan/03-gerbang-go-no-go.md` (disepakati 29 Nov 2026). Sumber kejadian: ekspor manual portal DIBI (jalur B, belum diverifikasi BNPB).

Definisi audit: kejadian berdampak = subtipe Banjir, Banjir Bandang, Banjir dan Tanah Longsor, Banjir Genangan dengan rumah rusak ringan + sedang + berat ≥ 5; digabung per kab/kota menjadi episode bila jaraknya ≤ 7 hari. Banjir Rob dikeluarkan (sensitivitas di bawah).

## Hasil gerbang

| Kriteria | Nilai | Status |
|---|---|---|
| Jumlah kab/kota memenuhi (≥ 5 episode dev) | 46 (ambang ≥ 50) | **gagal** |
| Kab/kota memenuhi per kelompok pulau | Bali-Nusa Tenggara 3, Jawa 20, Kalimantan-Sulawesi 7, Maluku-Papua 1, Sumatra 15 (ambang ≥ 3 tiap kelompok) | **gagal** |
| Episode berdampak data latih (kab/kota memenuhi) | 363 (ambang ≥ 500) | **gagal** |
| Perkiraan episode uji = laju dev × 3 | 121 (ambang ≥ 190) | **gagal** |
| Kelengkapan dampak minimal (≥ 1 kolom dampak > 0) | 95.1% (ambang ≥ 70%) | **lulus** |
| Kestabilan pelaporan: tahun dengan % semua-dampak-0 > 2× median | 1 tahun [2015] (median 4.6%, batas 9.3%; no-go bila > 2) | **lulus** |
| AUC akumulasi 3 hari maks [t−3, t] | 0.787 (ambang ≥ 0.65) | **lulus** |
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
| Bali-Nusa Tenggara | 41 | 3 | 77 |
| Jawa | 119 | 20 | 302 |
| Kalimantan-Sulawesi | 137 | 7 | 191 |
| Maluku-Papua | 63 | 1 | 56 |
| Sumatra | 154 | 15 | 253 |
| **Total** | 514 | 46 | 879 |

Rincian blok gabungan (deviasi 29 Nov 2026): Kalimantan 56 kab/kota, 0 memenuhi, 29 episode; Sulawesi 81 kab/kota, 7 memenuhi, 162 episode.

Episode berdampak semua kab/kota: 879 (perkiraan uji dari semua kab/kota: 293). Dengan Banjir Rob: 908.

## Hujan dan kejadian

AUC utama (semua kab/kota, hari kejadian berdampak vs hari lain): 0.787; 928 hari positif dari 1689518 kab/kota-hari.

- Hari mulai episode sebagai positif: 0.788 (879 positif)
- Hanya kab/kota memenuhi: 0.781
- Bali-Nusa Tenggara: 0.902
- Jawa: 0.792
- Kalimantan-Sulawesi: 0.746
- Maluku-Papua: 0.819
- Sumatra: 0.773

Catatan: hari IMERG = 07.00–07.00 WIB, tanggal DIBI = tanggal lokal; jendela [t−3, t] memuat hujan hari t yang sebagian jatuh sesudah kejadian. Hari di sekitar kejadian ikut sebagai negatif (konservatif).

![Hujan di sekitar episode besar](figures/audit_fase1_kejadian_besar.png)

## Kesimpulan otomatis

Ada kriteria yang **gagal**; ikuti urutan perubahan di gerbang (wilayah → definisi dampak → rentang tahun → peril) dan catat di `docs/deviation_log.md`. Keputusan go/no-go final menunggu cek Buku Data Bencana.
