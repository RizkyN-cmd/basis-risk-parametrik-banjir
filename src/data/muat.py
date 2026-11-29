"""Pemuat data bersama, termasuk penjaga data uji akhir (keputusan A8).

Data uji akhir hanya boleh dimuat bila `docs/analysis_plan.md` sudah dikunci,
yaitu baris "Dikunci:" sudah bertanggal (YYYY-MM-DD) dan status kerangka sudah
dihapus. Pembukaan pertama wajib dicatat manual di `docs/deviation_log.md`.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

AKAR = Path(__file__).resolve().parents[2]
INTERIM = AKAR / "data" / "interim"
RENCANA_ANALISIS = AKAR / "docs" / "analysis_plan.md"

# Kandidat tahun pengembangan: 2014–2022 (2010–2013 dikeluarkan: pelaporan dampak tidak stabil).
TAHUN_KANDIDAT_DEV = range(2014, 2023)
# Tahun yang gagal cek ±5% terhadap Buku Data Bencana dikeluarkan sesuai aturan gerbang
# (outputs/cek_buku_data.md, deviation_log 2026-11-29).
TAHUN_DIKELUARKAN = {2014: "Buku Data +6,6%", 2016: "Buku Data +6,3%"}
TAHUN_DEV = [t for t in TAHUN_KANDIDAT_DEV if t not in TAHUN_DIKELUARKAN]  # 2015, 2017–2022
TAHUN_UJI = range(2023, 2026)   # 2023–2025; geser satu tahun bila Buku Data 2025 belum terbit (A8)

BERKAS_DEV = INTERIM / "dibi_dev.parquet"
BERKAS_UJI = INTERIM / "dibi_uji_TERKUNCI.parquet"


def rencana_terkunci(teks: str | None = None) -> bool:
    """True bila rencana analisis bertanggal dan tidak lagi berstatus kerangka."""
    if teks is None:
        teks = RENCANA_ANALISIS.read_text(encoding="utf-8")
    bertanggal = re.search(r"^Dikunci:\s*\d{4}-\d{2}-\d{2}", teks, flags=re.M) is not None
    masih_kerangka = "BELUM DIKUNCI" in teks
    return bertanggal and not masih_kerangka


def muat_dibi_dev(semua_kandidat: bool = False) -> pd.DataFrame:
    """DIBI tahun pengembangan (TAHUN_DEV), semua jenis kejadian.

    semua_kandidat=True juga memuat tahun yang dikeluarkan (hanya untuk cek sumber, bukan analisis).
    """
    d = pd.read_parquet(BERKAS_DEV)
    return d if semua_kandidat else d[d["tahun"].isin(TAHUN_DEV)].reset_index(drop=True)


def muat_dibi_uji() -> pd.DataFrame:
    """DIBI tahun uji akhir. Dipakai sekali, sesudah rencana analisis dikunci."""
    if not rencana_terkunci():
        raise PermissionError(
            "Data uji akhir terkunci: docs/analysis_plan.md belum bertanggal dan dikunci (A8)."
        )
    return pd.read_parquet(BERKAS_UJI)
