"""Fase 3: episode target dan pencocokan pemicu–episode (docs/analysis_plan.md butir 2–3).

    python src/data/target.py

Keluaran: data/interim/episode_dev.parquet (semua definisi × D) dan
outputs/tables/target_jumlah_episode.csv (hanya jumlah episode; tanpa model, tanpa hujan).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

AKAR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dampak import FASILITAS, MIN_BANGUNAN, RUSAK, kriteria_bnpb  # noqa: E402
from muat import INTERIM, TAHUN_DEV  # noqa: E402

DEFINISI = ("utama", "longgar", "ketat")
D_UTAMA, D_SENSITIVITAS = 7, 3
JENDELA_UTAMA = (3, 0)          # [mulai − 3, akhir + 0]
JENDELA_SENSITIVITAS = (5, 1)   # [mulai − 5, akhir + 1]
MIN_RUSAK_KETAT = 5


def hari_memenuhi(panel: pd.DataFrame, definisi: str) -> pd.Series:
    """Penanda kab/kota-hari berdampak; dampak sudah dijumlah per kab/kota-hari (non-Rob)."""
    if definisi == "utama":
        return kriteria_bnpb(panel).any(axis=1)
    if definisi == "longgar":
        k = kriteria_bnpb(panel)
        c = panel[RUSAK + FASILITAS + ["rumah_terendam"]].sum(axis=1) >= MIN_BANGUNAN
        return k["a_meninggal"] | k["b_orang"] | c
    if definisi == "ketat":
        return panel[RUSAK].sum(axis=1) >= MIN_RUSAK_KETAT
    raise ValueError(f"definisi tidak dikenal: {definisi}")


def episode_dari_hari(hari: pd.DataFrame, d: int) -> pd.DataFrame:
    """Gabungkan hari berdampak (kode_kab, tanggal) per kab/kota bila jaraknya <= d hari."""
    h = hari[["kode_kab", "tanggal"]].drop_duplicates().sort_values(["kode_kab", "tanggal"])
    jeda = h.groupby("kode_kab")["tanggal"].diff().dt.days
    no = (jeda.isna() | (jeda > d)).cumsum()
    e = (h.groupby(no).agg(kode_kab=("kode_kab", "first"), mulai=("tanggal", "min"),
                           akhir=("tanggal", "max"), n_hari=("tanggal", "size"))
          .reset_index(drop=True))
    return e


def cocokkan(pemicu: pd.DataFrame, episode: pd.DataFrame,
             jendela: tuple[int, int] = JENDELA_UTAMA) -> tuple[pd.Series, pd.Series]:
    """Pencocokan satu-satu.

    Episode tercocok bila ada pemicu di [mulai − sebelum, akhir + sesudah] kab/kota yang sama.
    Tiap episode memakai pemicu paling awal di jendelanya; pemicu lain = tidak tercocok.
    Mengembalikan (episode_tercocok: bool per baris episode, pemicu_tercocok: bool per baris pemicu).
    """
    sebelum, sesudah = jendela
    ep_ok = pd.Series(False, index=episode.index)
    pm_ok = pd.Series(False, index=pemicu.index)
    for kode, e in episode.groupby("kode_kab"):
        p = pemicu[pemicu["kode_kab"] == kode].sort_values("tanggal")
        if p.empty:
            continue
        t = p["tanggal"].to_numpy()
        terpakai = np.zeros(len(p), dtype=bool)
        for i, r in e.sort_values("mulai").iterrows():
            lo = r["mulai"] - pd.Timedelta(days=sebelum)
            hi = r["akhir"] + pd.Timedelta(days=sesudah)
            cand = np.flatnonzero((t >= lo) & (t <= hi) & ~terpakai)
            if len(cand):
                terpakai[cand[0]] = True
                ep_ok[i] = True
        pm_ok[p.index[terpakai]] = True
    return ep_ok, pm_ok


def main() -> None:
    panel = pd.read_parquet(INTERIM / "panel_dev.parquet")
    if not set(panel["tahun"].unique()) <= set(TAHUN_DEV):
        raise ValueError("panel memuat tahun di luar pengembangan")
    semua, ringkas = [], []
    for definisi in DEFINISI:
        hari = panel.loc[hari_memenuhi(panel, definisi), ["kode_kab", "tanggal"]]
        for d in (D_UTAMA, D_SENSITIVITAS):
            e = episode_dari_hari(hari, d).assign(definisi=definisi, D=d)
            semua.append(e)
            per_kab = e.groupby("kode_kab").size()
            ringkas.append(dict(definisi=definisi, D=d, hari_berdampak=len(hari), episode=len(e),
                                episode_per_tahun=round(len(e) / len(TAHUN_DEV), 1),
                                kab_dengan_episode=int(per_kab.size),
                                kab_ge5=int((per_kab >= 5).sum())))
    ep = pd.concat(semua, ignore_index=True)
    ep.to_parquet(INTERIM / "episode_dev.parquet", index=False)
    t = pd.DataFrame(ringkas)
    keluar = AKAR / "outputs" / "tables" / "target_jumlah_episode.csv"
    keluar.parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(keluar, index=False)
    print(t.to_string(index=False))


if __name__ == "__main__":
    main()
