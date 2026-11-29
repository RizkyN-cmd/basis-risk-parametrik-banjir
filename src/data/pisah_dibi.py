"""Gabungkan ekspor DIBI per tahun lalu pisahkan pengembangan dan uji akhir (A8).

    python src/data/pisah_dibi.py

Masukan: data/raw/dibi_manual/dibi_TAHUN_diunduh-*.csv (tidak diubah).
Keluaran: data/interim/dibi_dev.parquet dan data/interim/dibi_uji_TERKUNCI.parquet
(read-only). Skrip ini tidak menghitung apa pun tentang isi kejadian; yang
dicetak hanya jumlah baris per berkas dan SHA-256 berkas uji.
"""
from __future__ import annotations

import hashlib
import os
import re
import stat
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from muat import AKAR, BERKAS_DEV, BERKAS_UJI, INTERIM, TAHUN_KANDIDAT_DEV, TAHUN_UJI  # noqa: E402

MENTAH = AKAR / "data" / "raw" / "dibi_manual"

# Header ekspor portal -> nama kolom metadata DIBI (docs/data_dictionary.md)
NAMA = {
    "id": "id",
    "Tanggal / Waktu Kejadian": "dt",
    "Minggu": "minggu",
    "Bulan": "bulan",
    "Tahun": "tahun",
    "Kode Provinsi": "kode_provinsi",
    "Provinsi": "provinsi",
    "Kode Kabupaten": "kode_kab",
    "Kabupaten": "kabupaten",
    "Kode Jenis Kejadian": "id_tipe_bencana",
    "Nama Kejadian": "nama_kejadian",
    "Jenis Bencana": "jenis_bencana",
    "is_bencana": "is_bencana",
    "Jumlah Kejadian": "jumlah_kejadian",
    "Meninggal": "meninggal",
    "Hilang": "hilang",
    "Luka / Sakit": "luka_sakit",
    "menderita_mengungsi": "menderita_mengungsi",
    "Rumah Rusak Berat": "rumah_rusak_berat",
    "Rumah Rusak Sedang": "rumah_rusak_sedang",
    "Rumah Rusak Ringan": "rumah_rusak_ringan",
    "Rumah Terendam": "rumah_terendam",
    "Satuan Pendidikan Rusak": "pendidikan_rusak",
    "Rumah Ibadat Rusak": "rumah_ibadat_rusak",
    "Fasilitas Pelayanan Kesehatan Rusak": "fasyankes_rusak",
    "Kantor Rusak": "kantor_rusak",
    "Jembatan Rusak": "jembatan_rusak",
}


def baca_tahun(p: Path) -> pd.DataFrame:
    # Kode wilayah dibaca sebagai teks agar "51.10" tidak menjadi 51.1
    d = pd.read_csv(p, dtype={"Kode Provinsi": str, "Kode Kabupaten": str, "id": str})
    if list(d.columns) != list(NAMA):
        raise ValueError(f"Header {p.name} berbeda dari ekspor yang tercatat")
    d = d.rename(columns=NAMA)
    d["dt"] = pd.to_datetime(d["dt"]).dt.normalize()  # jam 08:08:08 bukan jam nyata
    d["berkas_sumber"] = p.name
    return d


def tulis_readonly(d: pd.DataFrame, tujuan: Path) -> None:
    if tujuan.exists():
        os.chmod(tujuan, stat.S_IWRITE | stat.S_IREAD)
    d.to_parquet(tujuan, index=False)
    os.chmod(tujuan, stat.S_IREAD)


def main() -> None:
    berkas = {}
    for p in sorted(MENTAH.glob("dibi_*_diunduh-*.csv")):
        th = int(re.match(r"dibi_(\d{4})_", p.name).group(1))
        if th in berkas:
            raise ValueError(f"Dua ekspor untuk tahun {th}: pilih satu dan catat di data/README.md")
        berkas[th] = p
    kurang = [t for t in [*TAHUN_KANDIDAT_DEV, *TAHUN_UJI] if t not in berkas]
    if kurang:
        raise SystemExit(f"Ekspor tahun belum ada: {kurang}")

    INTERIM.mkdir(parents=True, exist_ok=True)
    for nama, tahun, tujuan in (("dev", TAHUN_KANDIDAT_DEV, BERKAS_DEV), ("uji", TAHUN_UJI, BERKAS_UJI)):
        d = pd.concat([baca_tahun(berkas[t]) for t in tahun], ignore_index=True)
        if not d["tahun"].isin(list(tahun)).all() or not d["dt"].dt.year.isin(list(tahun)).all():
            raise ValueError(f"Ada baris di luar tahun {nama}")
        tulis_readonly(d, tujuan)
        print(f"{nama}: {tujuan.relative_to(AKAR)} ({len(d)} baris semua jenis kejadian)")
    h = hashlib.sha256(BERKAS_UJI.read_bytes()).hexdigest()
    print("SHA-256 berkas uji:", h)


if __name__ == "__main__":
    main()
