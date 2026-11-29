"""Kerangka bersama Fase 6: anggaran, episode pemicu, kalibrasi ambang, evaluasi.

Semua tingkat pemicu memakai fungsi yang sama (analysis_plan butir 3, 7, 8, 10).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

AKAR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(AKAR / "src" / "data"))
from target import JENDELA_UTAMA, cocokkan  # noqa: E402

D_JEDA = 7
KALI_BATAS = 3


# ---------- anggaran (A5) ----------
def anggaran_kredibilitas(n_episode: pd.Series, n_tahun: int) -> tuple[pd.Series, float, float]:
    """λ̂_r Bühlmann Poisson–Gamma: Z·x̄_r + (1 − Z)·λ̄ dengan Z = n/(n + λ̄/a).

    n_episode: jumlah episode per kab/kota di tahun latih (semua kab/kota analisis, termasuk 0).
    Mengembalikan (λ̂ per kab/kota, λ̄, Z).
    """
    xbar = n_episode / n_tahun
    lam = float(xbar.mean())
    a = max(float(xbar.var(ddof=1)) - lam / n_tahun, 1e-9)
    z = n_tahun / (n_tahun + lam / a)
    return z * xbar + (1 - z) * lam, lam, z


def batas_bayar(k: float) -> int:
    return max(1, math.ceil(KALI_BATAS * k))


# ---------- episode pemicu (A3) ----------
def hari_pemicu(tanggal: np.ndarray, lewat: np.ndarray, batas: int | None, d: int = D_JEDA) -> np.ndarray:
    """Indeks hari pemicu bayar untuk satu kab/kota (tanggal terurut, `lewat` = indeks melewati ambang).

    Sesudah pemicu, hari lewat ambang dalam d hari berikutnya tidak membayar; maksimal `batas`
    pemicu per tahun kalender (None = tanpa batas).
    """
    idx = np.flatnonzero(lewat)
    keluar = []
    akhir = None
    hitung: dict[int, int] = {}
    for i in idx:
        t = tanggal[i]
        if akhir is not None and (t - akhir) <= np.timedelta64(d, "D"):
            continue
        th = int(str(t)[:4])
        if batas is not None and hitung.get(th, 0) >= batas:
            continue
        keluar.append(i)
        akhir = t
        hitung[th] = hitung.get(th, 0) + 1
    return np.asarray(keluar, dtype=int)


def kalibrasi_ambang(tanggal: np.ndarray, nilai: np.ndarray, k: float, n_tahun: int,
                     batas: int | None, d: int = D_JEDA) -> float:
    """Ambang τ sehingga jumlah episode pemicu per tahun ≈ k (pencarian biner pada nilai unik).

    Bila tidak bisa tepat, pilih τ yang jumlahnya paling dekat; seri → τ lebih tinggi.
    """
    target = k * n_tahun
    cand = np.unique(nilai[np.isfinite(nilai)])
    if len(cand) == 0:
        return np.inf
    lo, hi = 0, len(cand) - 1
    hitung = lambda j: len(hari_pemicu(tanggal, nilai >= cand[j], batas, d))  # noqa: E731
    # jumlah pemicu turun (hampir monoton) bila ambang naik
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if hitung(mid) > target:
            lo = mid
        else:
            hi = mid
    pilihan = [(abs(hitung(j) - target), -cand[j], cand[j]) for j in {lo, hi}]
    return min(pilihan)[2]


def pemicu_dengan_ambang(df: pd.DataFrame, kolom: str, tau: dict[str, float],
                         batas: dict[str, int | None], d: int = D_JEDA) -> pd.DataFrame:
    """df: kode_kab, tanggal, <kolom> (boleh juga kolom 'tau' per baris). Mengembalikan hari pemicu."""
    keluar = []
    for kode, g in df.groupby("kode_kab", sort=False):
        g = g.sort_values("tanggal")
        ambang = g["tau"].to_numpy() if "tau" in g else tau[kode]
        lewat = g[kolom].to_numpy() >= ambang
        i = hari_pemicu(g["tanggal"].to_numpy(), lewat, batas.get(kode), d)
        if len(i):
            keluar.append(pd.DataFrame({"kode_kab": kode, "tanggal": g["tanggal"].to_numpy()[i]}))
    if not keluar:
        return pd.DataFrame(columns=["kode_kab", "tanggal"])
    return pd.concat(keluar, ignore_index=True)


# ---------- evaluasi (A6) ----------
def nilai(pemicu: pd.DataFrame, episode: pd.DataFrame, jendela=JENDELA_UTAMA) -> dict:
    e_ok, p_ok = cocokkan(pemicu, episode, jendela)
    tp, n = int(e_ok.sum()), len(episode)
    fp = int((~p_ok).sum())
    return dict(N=n, TP=tp, FP=fp, bayar=len(pemicu),
                missed=1 - tp / n if n else np.nan,
                false_share=fp / (tp + fp) if (tp + fp) else np.nan)


def label_harian(kunci: pd.DataFrame, episode: pd.DataFrame, jendela=JENDELA_UTAMA) -> np.ndarray:
    """1 bila hari kab/kota jatuh di jendela pencocokan sebuah episode, [mulai − sebelum, akhir + sesudah]."""
    sebelum, sesudah = jendela
    rentang = []
    for r in episode.itertuples(index=False):
        hari = pd.date_range(r.mulai - pd.Timedelta(days=sebelum), r.akhir + pd.Timedelta(days=sesudah))
        rentang.append(pd.DataFrame({"kode_kab": r.kode_kab, "tanggal": hari}))
    pos = pd.concat(rentang).drop_duplicates().assign(_y=1)
    m = kunci[["kode_kab", "tanggal"]].merge(pos, on=["kode_kab", "tanggal"], how="left")
    return m["_y"].fillna(0).to_numpy(dtype=np.int8)
