"""Gambar utama paper: missed payout rate per pemicu di data uji, dengan acak dan oracle.

    python src/evaluation/gambar_paper.py

Sumber angka: outputs/tables/hasil_uji.csv dan data/interim/hasil_uji_perkab.parquet
(CI bootstrap klaster per kab/kota, 2.000 ulangan, benih 42). Keluaran: outputs/figures/gambar1_missed_uji.png
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

AKAR = Path(__file__).resolve().parents[2]
NAMA = {"T1": "T1\nhujan 3 hari", "T2B": "T2-B\nambang adaptif", "LR": "Regresi\nlogistik", "T3": "T3\nLightGBM"}


def main() -> None:
    per = pd.read_parquet(AKAR / "data" / "interim" / "hasil_uji_perkab.parquet")
    t = pd.read_csv(AKAR / "outputs" / "tables" / "hasil_uji.csv").set_index("model")
    rng = np.random.default_rng(42)
    kab = per.xs("T1", level="model").index.to_numpy()
    idx = [rng.choice(kab, len(kab)) for _ in range(2000)]
    est, lo, hi = [], [], []
    for m in NAMA:
        p = per.xs(m, level="model")
        est.append(1 - p["TP"].sum() / p["N"].sum())
        bs = [1 - p.loc[i, "TP"].sum() / p.loc[i, "N"].sum() for i in idx]
        lo.append(np.quantile(bs, 0.025)); hi.append(np.quantile(bs, 0.975))
    est, lo, hi = map(np.array, (est, lo, hi))
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    xs = np.arange(len(NAMA))
    ax.bar(xs, est, color="#4a78a8", width=0.6)
    ax.errorbar(xs, est, yerr=[est - lo, hi - est], fmt="none", ecolor="#222222", capsize=4, lw=1)
    ax.axhline(t.loc["Acak", "missed"], color="#c0504d", ls="--", lw=1)
    ax.axhline(t.loc["Oracle", "missed"], color="#5a9e5a", ls="--", lw=1)
    ax.text(-0.42, t.loc["Acak", "missed"] - 0.045, f"acak {t.loc['Acak', 'missed']:.2f}", ha="left", fontsize=8, bbox=dict(facecolor="white", edgecolor="none", pad=1), color="#c0504d")
    ax.text(-0.42, t.loc["Oracle", "missed"] + 0.015, f"oracle {t.loc['Oracle', 'missed']:.2f}", ha="left", fontsize=8, bbox=dict(facecolor="white", edgecolor="none", pad=1), color="#5a9e5a")
    for x, v in zip(xs, est):
        ax.text(x, v / 2, f"{v:.3f}", ha="center", color="white", fontsize=9)
    ax.set_xticks(xs, list(NAMA.values()), fontsize=8)
    ax.set_ylim(0, 1.02); ax.set_ylabel("missed payout rate")
    ax.set_title("Data uji 2023–2025: anggaran bayar sama, 312 kab/kota, 2.524 episode", fontsize=9)
    fig.tight_layout()
    fig.savefig(AKAR / "outputs" / "figures" / "gambar1_missed_uji.png", dpi=150)
    print(pd.DataFrame({"model": list(NAMA), "missed": est, "ci_bawah": lo, "ci_atas": hi}).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
