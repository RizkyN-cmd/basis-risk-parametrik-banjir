"""Hujan harian IMERG per kab/kota: rata-rata berbobot luas (keputusan Fase 0).

    python src/features/hujan_kabkota.py late
    python src/features/hujan_kabkota.py final

Bobot sel = fraksi sel yang tertutup poligon (exactextract) x cos(lintang), jadi
kab/kota yang lebih kecil dari satu sel tetap mendapat nilai sel yang menutupinya.
Keluaran: data/interim/hujan_imerg_{produk}.parquet (kode, tanggal, hujan_mm),
tanggal = hari UTC IMERG (07.00–07.00 WIB). Hanya hujan, tanpa data kejadian.
"""
from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import scipy.sparse as sp
import xarray as xr
from exactextract import exact_extract
from rasterio.transform import from_origin

AKAR = Path(__file__).resolve().parents[2]
INTERIM = AKAR / "data" / "interim"
KABKOTA = INTERIM / "kabkota.gpkg"


def grid_referensi(berkas: Path) -> tuple[np.ndarray, np.ndarray]:
    with xr.open_dataset(berkas) as d:
        return d["lon"].values.astype("float64"), d["lat"].values.astype("float64")


def matriks_bobot(kk: gpd.GeoDataFrame, lon: np.ndarray, lat: np.ndarray) -> sp.csr_matrix:
    """Matriks (n_kabkota x n_sel) berisi bobot ternormalisasi; sel diurutkan (lat dari utara, lon)."""
    res = 0.1
    if not (np.allclose(np.diff(lon), res, atol=1e-3) and np.allclose(np.diff(lat), res, atol=1e-6)):
        raise ValueError("Grid bukan 0,1 derajat teratur")
    nlat, nlon = len(lat), len(lon)
    tr = from_origin(lon[0] - res / 2, lat[-1] + res / 2, res, res)
    with rasterio.MemoryFile() as mf:
        with mf.open(driver="GTiff", width=nlon, height=nlat, count=1, dtype="float32",
                     crs="EPSG:4326", transform=tr) as r:
            r.write(np.zeros((1, nlat, nlon), dtype="float32"))
        with mf.open() as r:
            hasil = exact_extract(r, kk.to_crs("EPSG:4326"), ["cell_id", "coverage"],
                                  include_cols=["kode"], output="pandas")
    lat_baris = lat[::-1]  # baris 0 raster = lintang paling utara
    baris, kolom, nilai = [], [], []
    for i, (ids, cov) in enumerate(zip(hasil["cell_id"], hasil["coverage"])):
        ids, cov = np.asarray(ids, dtype=np.int64), np.asarray(cov, dtype=float)
        if len(ids) == 0:
            raise ValueError(f"Kab/kota {hasil['kode'].iat[i]} di luar grid")
        w = cov * np.cos(np.deg2rad(lat_baris[ids // nlon]))
        baris += [i] * len(ids); kolom += ids.tolist(); nilai += (w / w.sum()).tolist()
    if list(hasil["kode"]) != list(kk["kode"]):
        raise ValueError("Urutan keluaran exactextract berbeda dari masukan")
    return sp.csr_matrix((nilai, (baris, kolom)), shape=(len(kk), nlat * nlon))


def main(produk: str) -> None:
    folder = AKAR / "data" / "raw" / f"imerg_{produk}"
    berkas = sorted(folder.glob(f"{produk}_*.nc4"))
    if not berkas:
        raise SystemExit(f"Tidak ada berkas di {folder}")
    kk = gpd.read_file(KABKOTA).sort_values("kode").reset_index(drop=True)
    lon, lat = grid_referensi(berkas[0])
    W = matriks_bobot(kk, lon, lat)

    tanggal, blok = [], []
    for p in berkas:
        with xr.open_dataset(p) as d:
            if not (np.array_equal(d["lon"].values, lon.astype(d["lon"].dtype))
                    and np.allclose(d["lat"].values, lat)):
                raise ValueError(f"Grid {p.name} berbeda")
            x = d["precipitation"].isel(time=0).transpose("lat", "lon").values[::-1, :]
            tanggal.append(pd.Timestamp(d["time"].values[0]).normalize())
        if np.isnan(x).any():
            # sel hilang dibuang lalu bobot dinormalisasi ulang per kab/kota
            ada = (~np.isnan(x)).ravel().astype(float)
            v = (W @ np.nan_to_num(x).ravel()) / np.where(W @ ada > 0, W @ ada, np.nan)
        else:
            v = W @ x.ravel()
        blok.append(v.astype("float32"))

    H = np.vstack(blok)  # hari x kab/kota
    keluar = pd.DataFrame({
        "kode": np.tile(kk["kode"].to_numpy(), len(tanggal)),
        "tanggal": np.repeat(np.array(tanggal, dtype="datetime64[ns]"), len(kk)),
        "hujan_mm": H.ravel(),
    })
    tujuan = INTERIM / f"hujan_imerg_{produk}.parquet"
    keluar.to_parquet(tujuan, index=False)
    print(f"{tujuan.relative_to(AKAR)}: {len(tanggal)} hari x {len(kk)} kab/kota, "
          f"{tanggal[0].date()} s.d. {tanggal[-1].date()}, NaN = {int(np.isnan(H).sum())}")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("late", "final"):
        raise SystemExit("pakai: python src/features/hujan_kabkota.py late|final")
    main(sys.argv[1])
