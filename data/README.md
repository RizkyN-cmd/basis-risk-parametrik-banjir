# Data

Disiapkan 24 November 2026. Jejak unduhan (URL, ukuran, SHA-256) ada di `manifest.csv`. `raw/` tidak di-commit.

## Sudah ada di `raw/`

| Folder | Isi | Sumber | Lisensi | Catatan |
|---|---|---|---|---|
| `desinventar/` | Basis data bencana Indonesia, XML + SHP dalam zip | [DesInventar](https://www.desinventar.net/) | **cek** ketentuan situs | Tahun 1815–2020 di tag tanggal. XML 343 MB, baca bertahap (`iterparse`), jangan sekaligus. Berhenti 2020 |
| `batas/` | Batas kab/kota 2020, resolusi penuh dan sederhana | [geoBoundaries](https://www.geoboundaries.org/) (asal BPS/OCHA) | CC BY 3.0 IGO | 519 poligon: 5 di antaranya bukan kab/kota (Danau, Danau Toba, Hutan, Waduk Cirata, Wadung Kedungombo). **Tanpa kode wilayah**, hanya nama |
| `kode-wilayah/` | Kode Kemendagri 2016, 2018, 2020, 2022, 2023, 2025; penduduk; luas | [cahyadsn/wilayah](https://github.com/cahyadsn/wilayah) (commit dikunci) | MIT | Kompilasi pihak ketiga dari Kepmendagri, bukan rilis resmi. 514 kab/kota di versi 2018 sampai 2025. Format SQL; berkas 2016 memakai tanda kutip ganda |
| `cpc/` | Hujan harian berbasis penakar, 0,5°, jendela Indonesia, 2010–2025 | [NOAA PSL](https://psl.noaa.gov/data/gridded/data.cpc.globalprecip.html) | **cek** syarat kutip | Pembanding independen dari satelit, tetapi kasar dan jaringan penakar Indonesia jarang. Batas hari tiap negara berbeda |
| `imerg_late/` | IMERG Late V07 harian (`GPM_3IMERGDL`), 0,1°, jendela 94–142 BT, 12 LS–7 LU, satu file per hari UTC | [NASA GES DISC](https://disc.gsfc.nasa.gov/) lewat OPeNDAP, `src/data/unduh_imerg.py` | NASA GES DISC Data Policy: terbuka, wajib sitasi produk + DOI (**cek** DOI di halaman dataset) | Uji 3 hari (2020-01-01 s.d. 03) lolos 28 Nov 2026: dimensi (time, lon, lat) = 1 × 480 × 190, satuan mm/day, tanpa NaN. Hari UTC = 07.00–07.00 WIB. Login Earthdata dari `~/_netrc` (di luar repo). **Lengkap 29 Nov 2026:** 5.844 file (2010-01-01 s.d. 2025-12-31, tanpa hari hilang), 1,2 GB; 20170516 sempat timeout lalu diunduh ulang; semua file terbaca, grid 480 × 190, tidak ada yang seluruhnya NaN |
| `imerg_final/` | IMERG Final V07 harian (`GPM_3IMERGDF`), 0,1°, jendela sama dengan Late, satu file per hari UTC | [NASA GES DISC](https://disc.gsfc.nasa.gov/) lewat OPeNDAP, `src/data/unduh_imerg.py final` | NASA GES DISC Data Policy: terbuka, wajib sitasi produk + DOI (**cek** DOI di halaman dataset) | **Lengkap 29 Nov 2026:** 5.752 file (2010-01-01 s.d. 2025-09-30, tanpa hari hilang), 1,2 GB; dua kali terputus karena server OPeNDAP tidak terjangkau, dilanjutkan ulang; semua file terbaca, grid 480 × 190, tidak ada yang seluruhnya NaN. Dipakai untuk uji robustness (bukan pemicu operasional) |
| `dibi_manual/` | DIBI BNPB, tabel dampak per kejadian, jenis **Banjir**, satu file per tahun 2010–2025 (27 kolom, `id` unik lintas tahun) | [dibi.bnpb.go.id](https://dibi.bnpb.go.id/), dashboard *Data Informasi Bencana Indonesia* → tab Tabular → ekspor CSV manual, 28 Nov 2026 | **cek** syarat pakai BNPB | Jalur B (portal), integritas belum terverifikasi: wajib cek silang dengan Buku Data Bencana sebelum dipakai. Kategori "Banjir dan Tanah Longsor" tidak ada di filter; subjenis muncul di `Nama Kejadian` (Banjir, Banjir Bandang, Banjir Genangan, Banjir Rob, Banjir dan Tanah Longsor) hanya di sebagian tahun. Semua `is_bencana` = True (filter aktif atau memang begitu: belum pasti). Jam kejadian selalu `08:08:08` (isian bawaan): pakai tanggal saja |
| `dokumen/` | Juklak standar data kejadian dan dampak bencana (BNPB, 2023) | UNFPA Indonesia | dokumen publik | Definisi resmi ambang kejadian dan kelas kerusakan. Nomor dokumennya kosong, jadi pastikan versi final |
| `buku_data/` | Buku Data Bencana Indonesia BNPB, edisi 2014, 2015, 2016, 2017, 2018, 2020, 2022 (PDF), dinamai `buku_data_bencana_TAHUN.pdf` | situs BNPB, unduh manual pemilik 29 Nov 2026 (nama asli berkas tercatat di `manifest.csv`) | publikasi pemerintah, **cek** syarat kutip | Edisi 2019 dan 2021 tidak ditemukan. Angka banjir per tahun dibaca manual ke `src/evaluation/cek_buku_data.py` (sumber halaman dicatat); buku 2014–2016 memisahkan kategori Banjir dan Tanah Longsor. Hasil cek ±5%: `outputs/cek_buku_data.md` |

## Belum ada, perlu tindakan orang

| Data | Kenapa belum | Langkah |
|---|---|---|
| DIBI BNPB resmi (jalur A) | Ekspor portal sudah ada (`dibi_manual/`) tetapi belum terverifikasi; permintaan resmi ke BNPB belum dikirim | `persiapan/02-unduhan-manual.md` bagian 1 |
| Buku Data Bencana 2019, 2021, 2023–2025 | Tidak ditemukan / belum dicari pemilik | bagian 3 |
| Batas + kode BPS (HDX COD) | Server tidak menjawab saat penyiapan | bagian 4 |
| Stasiun BMKG, ERA5 (opsional) | Butuh akun | bagian 5 |

## Turunan (dibuat kode, 29 Nov 2026)

| Berkas | Dibuat oleh | Isi | Di-commit? |
|---|---|---|---|
| `processed/kabkota.csv` | `src/data/wilayah.py` | 514 kab/kota: kode dan nama Kemendagri 2025, kode provinsi, kelompok pulau (blok spatial CV, A7), `shapeID`/`shapeName` geoBoundaries. Atribusi: cahyadsn/wilayah (MIT), geoBoundaries (CC BY 3.0 IGO) | ya |
| `interim/kabkota.gpkg` | `src/data/wilayah.py` | poligon geoBoundaries + kode Kemendagri (5 poligon bukan kab/kota dibuang; 11 nama dicocokkan lewat alias, mis. Toba Samosir → Toba, Mamuju Utara → Pasangkayu) | tidak |
| `interim/dibi_dev.parquet` | `src/data/pisah_dibi.py` | DIBI tahun kandidat pengembangan 2014–2022 (2010–2013 dikeluarkan 29 Nov 2026); `muat_dibi_dev()` hanya mengembalikan `TAHUN_DEV` = 2015, 2017–2022 (2014 dan 2016 gagal cek Buku Data), semua jenis kejadian, nama kolom metadata, `dt` tanpa jam; read-only | tidak |
| `interim/dibi_uji_TERKUNCI.parquet` | `src/data/pisah_dibi.py` | DIBI 2023–2025; hanya terbaca lewat `muat.muat_dibi_uji()` setelah `docs/analysis_plan.md` dikunci (A8); read-only. SHA-256 saat dibuat: `abf59570177bf6e299634d0cffca5f68879d7d4e17b567bfc9f38e937db8780d` | tidak |
| `interim/hujan_imerg_{late,final}.parquet` | `src/features/hujan_kabkota.py` | hujan harian per kab/kota (mm), rata-rata berbobot luas (fraksi sel × cos lintang); Late 5.844 hari, Final 5.752 hari, tanpa NaN | tidak |
| `interim/kejadian_banjir_dev.parquet`, `interim/panel_dev.parquet` | `src/data/panel.py` | tabel kejadian banjir bersih (12 duplikat persis dibuang) dan panel kab/kota × hari tahun pengembangan (1.313.784 baris); kolom di `docs/data_dictionary.md` | tidak |

Kode Kabupaten DIBI memakai kode Kemendagri terbaru untuk semua tahun (termasuk provinsi Papua pemekaran 2022), jadi DIBI digabung ke tabel kab/kota lewat kode; semua kode di data pengembangan ada di Kemendagri 2025.

`processed/` boleh di-commit kalau kecil dan lisensi sumbernya mengizinkan.
