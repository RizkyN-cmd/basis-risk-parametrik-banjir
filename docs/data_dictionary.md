# Kamus data

Kolom sumber dibaca dari struktur file atau metadata, bukan dari isi data. Dataset gabungan diisi di Fase 2.

## DIBI (tabel dampak kejadian bencana, menurut metadata portal 24 Nov 2026)

`id`, `dt`, `minggu`, `bulan`, `tahun`, `id_provinsi_sdi`, `provinsi`, `id_kab_sdi`, `kabupaten`, `id_tipe_bencana`, `jenis_bencana`, `kategori_bencana`, `is_bencana`, `jumlah_kejadian`, `meninggal`, `hilang`, `luka_sakit`, `menderita_mengungsi`, `rumah_rusak_berat`, `rumah_rusak_sedang`, `rumah_rusak_ringan`, `rumah_terendam`, `pendidikan_rusak`, `rumah_ibadat_rusak`, `fasyankes_rusak`, `kantor_rusak`, `jembatan_rusak`. Dataset juga memuat `estimasi_kerugian_rumah` (rumus belum diketahui).

## DIBI ekspor portal (`data/raw/dibi_manual/`, dibaca 28 Nov 2026)

Header CSV: `id`, `Tanggal / Waktu Kejadian`, `Minggu`, `Bulan`, `Tahun`, `Kode Provinsi`, `Provinsi`, `Kode Kabupaten` (format Kemendagri, mis. `51.08`), `Kabupaten`, `Kode Jenis Kejadian`, `Nama Kejadian`, `Jenis Bencana`, `is_bencana`, `Jumlah Kejadian`, `Meninggal`, `Hilang`, `Luka / Sakit`, `menderita_mengungsi`, `Rumah Rusak Berat`, `Rumah Rusak Sedang`, `Rumah Rusak Ringan`, `Rumah Terendam`, `Satuan Pendidikan Rusak`, `Rumah Ibadat Rusak`, `Fasilitas Pelayanan Kesehatan Rusak`, `Kantor Rusak`, `Jembatan Rusak`. Kolom `estimasi_kerugian_rumah` tidak ikut di ekspor ini. Jam di `Tanggal / Waktu Kejadian` selalu `08:08:08` (bukan jam nyata). `Banjir Rob` (pasang laut) bukan dipicu hujan: aturan eksklusinya diputuskan di Fase 3.

## DesInventar (tag `fichas` di XML)

Tanggal `fechano`/`fechames`/`fechadia`; jenis `evento` (termasuk BANJIR dan BANJIR DAN TANAH LONGSOR); wilayah `level0`–`level2`, `name0`–`name2`; dampak `muertos`, `desaparece`, `heridos`, `afectados`, `damnificados`, `evacuados`, `vivdest`, `vivafec`; penanda `hay_*`. Arti persisnya dicek ke tag `diccionario` dan panduan DesInventar. Kolom tambahan khusus Indonesia ada di tag `extension`.

## CPC (`cpc_precip_idn_TAHUN.npz`)

`precip_mm` (hari × lat × lon, hilang = NaN), `lat`, `lon`, `time`, `time_units`.

## Tabel kab/kota (`data/processed/kabkota.csv`)

`kode` (Kemendagri 2025, `PP.KK`), `nama`, `kode_provinsi`, `kelompok_pulau` (Sumatra, Jawa, Bali-Nusa Tenggara, Kalimantan, Sulawesi, Maluku-Papua), `shapeID`, `shapeName` (geoBoundaries).

## DIBI interim (`data/interim/dibi_dev.parquet`, `dibi_uji_TERKUNCI.parquet`)

Kolom ekspor portal diganti ke nama metadata: `id`, `dt` (tanggal, jam dibuang), `minggu`, `bulan`, `tahun`, `kode_provinsi`, `provinsi`, `kode_kab`, `kabupaten`, `id_tipe_bencana`, `nama_kejadian`, `jenis_bencana`, `is_bencana`, `jumlah_kejadian`, `meninggal`, `hilang`, `luka_sakit`, `menderita_mengungsi`, `rumah_rusak_berat`, `rumah_rusak_sedang`, `rumah_rusak_ringan`, `rumah_terendam`, `pendidikan_rusak`, `rumah_ibadat_rusak`, `fasyankes_rusak`, `kantor_rusak`, `jembatan_rusak`, `berkas_sumber`.

## Hujan per kab/kota (`data/interim/hujan_imerg_{late,final}.parquet`)

`kode`, `tanggal` (hari UTC IMERG = 07.00–07.00 WIB), `hujan_mm` (rata-rata berbobot luas, float32).

## Tabel kejadian banjir (`data/interim/kejadian_banjir_dev.parquet`, `src/data/panel.py`)

Satu baris per laporan DIBI subtipe banjir (termasuk Rob), tahun pengembangan, duplikat persis dibuang. Kolom: `id`, `kode_kab`, `dt`, `tahun`, `bulan`, `nama_kejadian`, `rob` (bool), `jumlah_kejadian`, kolom dampak (`meninggal`, `hilang`, `luka_sakit`, `menderita_mengungsi`, `rumah_rusak_ringan/sedang/berat`, `rumah_terendam`, `pendidikan_rusak`, `rumah_ibadat_rusak`, `fasyankes_rusak`, `kantor_rusak`, `jembatan_rusak`), `a_meninggal`, `b_orang`, `c_bangunan` (butir ambang Juklak BNPB, `src/data/dampak.py`), `memenuhi_bnpb`.

## Dataset gabungan kabupaten × tanggal (`data/interim/panel_dev.parquet`, `src/data/panel.py`)

Satu baris per kab/kota × hari tahun pengembangan (514 × 2.556 hari). Tanpa target, episode, atau fitur lag (Fase 3–4).

| Kolom | Arti |
|---|---|
| `kode_kab`, `kode_provinsi`, `kelompok_pulau` | kunci wilayah (Kemendagri 2025) dan blok spatial CV |
| `tanggal`, `tahun`, `bulan` | tanggal lokal DIBI = hari UTC IMERG yang sama (lihat `decisions.md`) |
| `hujan_late`, `hujan_final` | hujan harian berbobot luas, mm (Late = utama; Final = sensitivitas) |
| `ada_banjir` | ada ≥ 1 laporan banjir non-Rob hari itu |
| `n_laporan` | jumlah laporan banjir non-Rob (beberapa laporan sehari = satu kejadian, Juklak 4c) |
| `memenuhi_bnpb` | minimal satu laporan hari itu memenuhi ambang Juklak butir a–c |
| `n_rob` | jumlah laporan Banjir Rob (dipisah) |
| kolom dampak | jumlah dari semua laporan non-Rob hari itu |

## Episode target (`data/interim/episode_dev.parquet`, `src/data/target.py`)

Satu baris per episode: `kode_kab`, `mulai`, `akhir`, `n_hari` (hari berdampak dalam episode), `definisi` (`utama`, `longgar`, `ketat`), `D` (7 utama, 3 sensitivitas). Definisi di `docs/analysis_plan.md` butir 2. Jumlah per definisi: `outputs/tables/target_jumlah_episode.csv`.

## Fitur (`data/interim/fitur_dev.parquet`, `src/features/fitur.py`)

Kunci `kode_kab`, `tanggal` (tahun pengembangan). Daftar fitur, kelompok, status operasional, dan alasannya: `outputs/tables/fitur_daftar.csv`. Semua fitur hari t hanya memakai hujan sampai t (diuji di `tests/test_fitur.py`); `awal_4_30` dan `api` tidak memakai hujan t−3..t. `h3_pctl` dan `h3_rasio_p99` memakai sebaran hujan kab/kota sendiri di tahun pengembangan (tanpa label). Fitur `_final` tidak operasional (latensi IMERG Final ±3,5 bulan), hanya untuk sensitivitas. Korelasi antar fitur: `outputs/tables/fitur_korelasi.csv`; stabilitas antar kelompok pulau: `outputs/tables/fitur_stabilitas_pulau.csv`.

