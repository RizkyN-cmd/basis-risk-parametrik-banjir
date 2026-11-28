"""Unduh subset Indonesia dari IMERG harian V07 (Late atau Final) lewat OPeNDAP.

BELUM PERNAH DIJALANKAN: butuh akun NASA Earthdata (lihat persiapan/02-unduhan-manual.md).
Uji dulu 3 hari dan periksa hasilnya sebelum menarik semua tahun:

    python src/data/unduh_imerg.py late 2020-01-01 2020-01-03
    python src/data/unduh_imerg.py late 2010-01-01 2025-12-31
    python src/data/unduh_imerg.py final 2010-01-01 2025-09-30

Kredensial dibaca earthaccess dari file .netrc / variabel lingkungan atau diminta
di terminal. Jangan menulis kata sandi di kode atau di repo.
"""
from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

import earthaccess

AKAR = Path(__file__).resolve().parents[2]
PRODUK = {"late": "GPM_3IMERGDL", "final": "GPM_3IMERGDF"}

# Grid IMERG 0,1 derajat, urutan dimensi (time, lon, lat); pusat sel -179,95 dan -89,95.
LON0, LON1 = 2740, 3219   # 94 s.d. 142 BT
LAT0, LAT1 = 780, 969     # 12 LS s.d. 7 LU
CE = (f"/precipitation[0:1:0][{LON0}:1:{LON1}][{LAT0}:1:{LAT1}];"
      f"/lon[{LON0}:1:{LON1}];/lat[{LAT0}:1:{LAT1}];/time")


def url_opendap(granule) -> str:
    for u in granule["umm"]["RelatedUrls"]:
        if u.get("Subtype") == "OPENDAP DATA":
            return u["URL"]
    raise KeyError("granule tanpa tautan OPeNDAP")


def main(versi: str, awal: str, akhir: str) -> None:
    a, b = date.fromisoformat(awal), date.fromisoformat(akhir)
    folder = AKAR / "data" / "raw" / f"imerg_{versi}"
    folder.mkdir(parents=True, exist_ok=True)
    earthaccess.login()
    sesi = earthaccess.get_requests_https_session()
    gagal = []
    for th in range(a.year, b.year + 1):
        t0, t1 = max(a, date(th, 1, 1)), min(b, date(th, 12, 31))
        for g in earthaccess.search_data(short_name=PRODUK[versi], version="07",
                                         temporal=(f"{t0}T00:00:00", f"{t1}T23:59:59")):
            url = url_opendap(g)
            tgl = re.search(r"3IMERG\.(\d{8})", url).group(1)
            tujuan = folder / f"{versi}_{tgl}.nc4"
            if tujuan.exists():
                continue
            try:
                r = sesi.get(url + ".dap.nc4", params={"dap4.ce": CE}, timeout=180)
                r.raise_for_status()
                if r.content[:4] not in (b"\x89HDF", b"CDF\x01", b"CDF\x02"):
                    raise ValueError("jawaban bukan NetCDF (cek login dan izin aplikasi GES DISC)")
                tujuan.write_bytes(r.content)
            except Exception as e:  # dicatat lalu lanjut; jalankan ulang untuk mengisi yang kosong
                gagal.append((tgl, str(e)[:120]))
                if len(gagal) > 20:
                    raise SystemExit(f"Terlalu banyak gagal, berhenti. Terakhir: {gagal[-1]}")
        print(th, "selesai")
    print("gagal:", gagal or "tidak ada")


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in PRODUK:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
