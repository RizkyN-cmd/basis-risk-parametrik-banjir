"""Tabel kab/kota: kode Kemendagri 2025 <-> poligon geoBoundaries <-> kelompok pulau.

    python src/data/wilayah.py

Keluaran:
- data/processed/kabkota.csv   kode, nama, kode_provinsi, kelompok_pulau, shapeID, shapeName
- data/interim/kabkota.gpkg    poligon geoBoundaries dengan kode Kemendagri

DIBI memakai kode Kemendagri terbaru untuk semua tahun (termasuk provinsi Papua
pemekaran 2022), jadi DIBI digabung lewat kode, bukan nama. geoBoundaries tidak
punya kode, jadi dicocokkan lewat nama dengan daftar alias di bawah.
"""
from __future__ import annotations

import re
from pathlib import Path

import geopandas as gpd
import pandas as pd

AKAR = Path(__file__).resolve().parents[2]
RAW = AKAR / "data" / "raw"
SQL = RAW / "kode-wilayah" / "wilayah_2025.sql"
BATAS = RAW / "batas" / "geoBoundaries-IDN-ADM2.geojson"
KELUAR_CSV = AKAR / "data" / "processed" / "kabkota.csv"
KELUAR_GPKG = AKAR / "data" / "interim" / "kabkota.gpkg"

# Poligon geoBoundaries yang bukan kab/kota (danau, waduk, hutan)
BUKAN_KABKOTA = {"danau", "danautoba", "hutan", "wadukcirata", "wadungkedungombo"}

# Nama geoBoundaries (sudah dinormalisasi) -> kode Kemendagri 2025, untuk nama yang berubah/berbeda
ALIAS_GB = {
    "tobasamosir": "12.12",            # kini Kabupaten Toba
    "kepulauanseribu": "31.01",
    "kotajakartapusat": "31.71",
    "kotajakartautara": "31.72",
    "kotajakartabarat": "31.73",
    "kotajakartaselatan": "31.74",
    "kotajakartatimur": "31.75",
    "mahakamhulu": "64.11",
    "siautagulandangbiaro": "71.09",
    "mamujuutara": "76.01",            # kini Kabupaten Pasangkayu
    "malukutenggarabarat": "81.03",    # kini Kabupaten Kepulauan Tanimbar
}

# Blok spatial CV (A7), ditetapkan dari dua digit kode provinsi sebelum data kejadian dilihat
# (6 blok; lihat docs/deviation_log.md untuk penggabungan sementara yang sudah dibatalkan)
KELOMPOK_PULAU = {
    "Sumatra": ["11", "12", "13", "14", "15", "16", "17", "18", "19", "21"],
    "Jawa": ["31", "32", "33", "34", "35", "36"],
    "Bali-Nusa Tenggara": ["51", "52", "53"],
    # Sempat digabung "Kalimantan-Sulawesi" lalu dipisah lagi setelah definisi dampak
    # diganti ke ambang BNPB (deviation_log 2026-11-29)
    "Kalimantan": ["61", "62", "63", "64", "65"],
    "Sulawesi": ["71", "72", "73", "74", "75", "76"],
    "Maluku-Papua": ["81", "82", "91", "92", "93", "94", "95", "96"],
}
PROV_KE_PULAU = {p: k for k, ps in KELOMPOK_PULAU.items() for p in ps}


def norm(s: str) -> str:
    s = s.lower().strip()
    s = re.sub(r"^(kabupaten|kab\.)\s+", "", s)
    s = re.sub(r"[^a-z0-9]", "", s)
    return s


def baca_kemendagri() -> pd.DataFrame:
    teks = SQL.read_text(encoding="utf-8")
    k = pd.DataFrame(re.findall(r"\('(\d{2}\.\d{2})','([^']+)'\)", teks), columns=["kode", "nama"])
    k["nama"] = k["nama"].str.strip()
    k["kode_provinsi"] = k["kode"].str[:2]
    k["kelompok_pulau"] = k["kode_provinsi"].map(PROV_KE_PULAU)
    if k["kelompok_pulau"].isna().any():
        raise ValueError(f"Provinsi tanpa kelompok pulau: {sorted(k.loc[k.kelompok_pulau.isna(), 'kode_provinsi'].unique())}")
    return k


def bangun() -> gpd.GeoDataFrame:
    k = baca_kemendagri()
    g = gpd.read_file(BATAS)
    g["n"] = g["shapeName"].map(norm)
    g = g[~g["n"].isin(BUKAN_KABKOTA)].copy()
    peta = dict(zip(k["nama"].map(norm), k["kode"])) | ALIAS_GB
    g["kode"] = g["n"].map(peta)
    if g["kode"].isna().any():
        raise ValueError(f"Poligon tanpa kode: {g.loc[g.kode.isna(), 'shapeName'].tolist()}")
    if g["kode"].duplicated().any() or set(g["kode"]) != set(k["kode"]):
        raise ValueError("Pemetaan poligon ke kode tidak satu-satu")
    return k.merge(g[["kode", "shapeID", "shapeName", "geometry"]], on="kode").pipe(gpd.GeoDataFrame, crs=g.crs)


def main() -> None:
    kk = bangun()
    KELUAR_CSV.parent.mkdir(parents=True, exist_ok=True)
    KELUAR_GPKG.parent.mkdir(parents=True, exist_ok=True)
    kk.drop(columns="geometry").sort_values("kode").to_csv(KELUAR_CSV, index=False)
    kk.to_file(KELUAR_GPKG, driver="GPKG")
    print(f"{len(kk)} kab/kota ->", KELUAR_CSV.relative_to(AKAR), "dan", KELUAR_GPKG.relative_to(AKAR))
    print(kk.groupby("kelompok_pulau").size().to_string())


if __name__ == "__main__":
    main()
