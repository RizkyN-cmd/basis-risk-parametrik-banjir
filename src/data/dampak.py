"""Kolom dampak DIBI dan ambang batas kejadian bencana Juklak BNPB 2023 (butir a–c).

Satu sumber definisi untuk audit (Fase 1) dan dataset gabungan (Fase 2).
Definisi target final (k, h) diputuskan di Fase 3.
"""
from __future__ import annotations

import pandas as pd

RUSAK = ["rumah_rusak_ringan", "rumah_rusak_sedang", "rumah_rusak_berat"]
FASILITAS = ["pendidikan_rusak", "rumah_ibadat_rusak", "fasyankes_rusak", "kantor_rusak"]
KORBAN = ["meninggal", "hilang", "luka_sakit", "menderita_mengungsi"]
KOLOM_DAMPAK = KORBAN + RUSAK + ["rumah_terendam"] + FASILITAS + ["jembatan_rusak"]

SUBTIPE_UTAMA = ["Banjir", "Banjir Bandang", "Banjir dan Tanah Longsor", "Banjir Genangan"]
ROB = "Banjir Rob"

MIN_MENINGGAL = 1
MIN_ORANG = 50      # luka_sakit + menderita_mengungsi
MIN_BANGUNAN = 5    # rumah rusak R+S+B + fasilitas publik rusak (terendam tidak dihitung)


def kriteria_bnpb(d: pd.DataFrame) -> pd.DataFrame:
    """Tiga kolom boolean: butir a, b, c ambang batas kejadian bencana Juklak BNPB."""
    f = d[RUSAK + FASILITAS + ["meninggal", "luka_sakit", "menderita_mengungsi"]].fillna(0)
    return pd.DataFrame({
        "a_meninggal": f["meninggal"] >= MIN_MENINGGAL,
        "b_orang": (f["luka_sakit"] + f["menderita_mengungsi"]) >= MIN_ORANG,
        "c_bangunan": f[RUSAK + FASILITAS].sum(axis=1) >= MIN_BANGUNAN,
    }, index=d.index)


def berdampak(d: pd.DataFrame) -> pd.Series:
    return kriteria_bnpb(d).any(axis=1)
