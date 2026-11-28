"""Unduh data pendukung yang terbuka tanpa login, lalu catat di data/manifest.csv.

Jalankan dari akar repo:
    python src/data/unduh_publik.py                  # semua
    python src/data/unduh_publik.py batas kode       # kelompok tertentu

Kelompok: batas, kode, desinventar, juklak, cpc.
File yang sudah ada dilewati. Skrip ini TIDAK mengambil DIBI (lihat
persiapan/02-unduhan-manual.md) dan TIDAK mengambil IMERG (unduh_imerg.py).
"""
from __future__ import annotations

import csv
import hashlib
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import requests

AKAR = Path(__file__).resolve().parents[2]
RAW = AKAR / "data" / "raw"
MANIFEST = AKAR / "data" / "manifest.csv"
KOLOM = ["path", "bytes", "sha256", "url", "diunduh_utc", "catatan"]

# Jendela Indonesia untuk subset grid (derajat).
LAT_MIN, LAT_MAX, LON_MIN, LON_MAX = -12.0, 7.0, 94.0, 142.0
CPC_TAHUN = range(2010, 2026)

GB = "https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/IDN/ADM2/"
# Commit dikunci supaya unduhan ulang menghasilkan file yang sama.
WILAYAH = "https://raw.githubusercontent.com/cahyadsn/wilayah/c2eff0881e3c75b8822f8c84ea9d23affc11aadb/db/"

BERKAS = {
    "batas": [
        (GB + "geoBoundaries-IDN-ADM2.geojson", "batas/geoBoundaries-IDN-ADM2.geojson", "batas kab/kota 2020, resolusi penuh"),
        (GB + "geoBoundaries-IDN-ADM2_simplified.geojson", "batas/geoBoundaries-IDN-ADM2_simplified.geojson", "versi sederhana untuk peta"),
    ],
    "kode": [
        (WILAYAH + "wilayah.sql", "kode-wilayah/wilayah_2025.sql", "kode Kemendagri (Kepmendagri 300.2.2-2430/2025)"),
        (WILAYAH + "wilayah_penduduk.sql", "kode-wilayah/wilayah_penduduk.sql", "penduduk per kab/kota"),
        (WILAYAH + "wilayah_luas.sql", "kode-wilayah/wilayah_luas.sql", "luas per kab/kota"),
    ] + [
        (WILAYAH + f"archive/wilayah_{th}.sql", f"kode-wilayah/wilayah_{th}.sql", f"kode Kemendagri versi {th}, untuk melacak perubahan kode")
        for th in (2016, 2018, 2020, 2022, 2023)
    ],
    "desinventar": [("https://www.desinventar.net/DesInventar/download/DI_export_idn.zip", "desinventar/DI_export_idn.zip", "DesInventar Indonesia, pembanding/cadangan DIBI")],
    "juklak": [("https://indonesia.unfpa.org/sites/default/files/pub-pdf/juklak_standar_data_kejadian_dan_dampak_bencana.pdf", "dokumen/juklak_standar_data_bencana_bnpb.pdf", "definisi resmi kejadian dan dampak")],
}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def catat(p: Path, url: str, catatan: str) -> None:
    baris = []
    rel = p.relative_to(AKAR).as_posix()
    if MANIFEST.exists():
        with MANIFEST.open(newline="", encoding="utf-8") as f:
            baris = [b for b in csv.DictReader(f) if b["path"] != rel]
    baris.append(dict(path=rel, bytes=p.stat().st_size, sha256=sha256(p), url=url,
                      diunduh_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), catatan=catatan))
    with MANIFEST.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, KOLOM)
        w.writeheader()
        w.writerows(sorted(baris, key=lambda b: b["path"]))


def unduh(url: str, tujuan: Path) -> None:
    tujuan.parent.mkdir(parents=True, exist_ok=True)
    sementara = tujuan.with_suffix(tujuan.suffix + ".part")
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        n = 0
        with sementara.open("wb") as f:
            for blok in r.iter_content(1 << 20):
                n += f.write(blok)
        harap = r.headers.get("Content-Length")
        if harap and "Content-Encoding" not in r.headers and int(harap) != n:
            raise IOError(f"{url}: {n} dari {harap} byte")
    sementara.replace(tujuan)


def unduh_cpc() -> None:
    """CPC global 0,5 derajat: unduh per tahun, simpan jendela Indonesia saja (npz)."""
    import h5py
    import numpy as np

    for th in CPC_TAHUN:
        tujuan = RAW / "cpc" / f"cpc_precip_idn_{th}.npz"
        if tujuan.exists():
            print("lewati", tujuan.name)
            continue
        tujuan.parent.mkdir(parents=True, exist_ok=True)
        url = f"https://downloads.psl.noaa.gov/Datasets/cpc_global_precip/precip.{th}.nc"
        with tempfile.TemporaryDirectory() as t:
            nc = Path(t) / "x.nc"
            unduh(url, nc)
            with h5py.File(nc, "r") as f:
                lat, lon, waktu = f["lat"][:], f["lon"][:], f["time"][:]
                satuan = f["time"].attrs["units"]
                satuan = satuan.decode() if isinstance(satuan, bytes) else str(np.ravel(satuan)[0])
                i = np.where((lat >= LAT_MIN) & (lat <= LAT_MAX))[0]
                j = np.where((lon >= LON_MIN) & (lon <= LON_MAX))[0]
                v = f["precip"]
                a = v[:, i.min():i.max() + 1, j.min():j.max() + 1].astype("float32")
                for k in ("missing_value", "_FillValue"):
                    if k in v.attrs:
                        a[a == np.ravel(v.attrs[k])[0]] = np.nan
                a[a < 0] = np.nan
                for k, fn in (("scale_factor", np.multiply), ("add_offset", np.add)):
                    if k in v.attrs:
                        a = fn(a, np.float32(np.ravel(v.attrs[k])[0]))
        np.savez_compressed(tujuan, precip_mm=a, lat=lat[i], lon=lon[j], time=waktu, time_units=satuan)
        catat(tujuan, url, "subset Indonesia dari file global; mm/hari, nilai hilang = NaN")
        print("selesai", tujuan.name, a.shape)


def main() -> None:
    minta = sys.argv[1:] or [*BERKAS, "cpc"]
    for k in minta:
        if k == "cpc":
            unduh_cpc()
            continue
        for url, rel, catatan in BERKAS[k]:
            p = RAW / rel
            if p.exists():
                print("lewati", rel)
                continue
            unduh(url, p)
            catat(p, url, catatan)
            print("selesai", rel, p.stat().st_size)


if __name__ == "__main__":
    main()
