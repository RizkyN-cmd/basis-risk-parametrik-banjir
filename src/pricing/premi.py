"""Fase 8: pricing ilustratif per tingkat pemicu (analysis_plan butir 11).

    python src/pricing/premi.py

Payout biner 1 satuan per episode pemicu. Dasar harga = pemicu OOF LOYO di tahun
pengembangan (data/interim/hasil_loyo_perkab.parquet: jumlah bayar per kab/kota per tahun),
bukan data uji. Data uji hanya dipakai untuk membandingkan bayar nyata 2023–2025 dengan premi.

- Expected payout E[S] = burning cost tahunan portofolio (rata-rata 7 tahun).
- Model frekuensi per kab/kota-tahun: Poisson vs Binomial Negatif (rata-rata per kab/kota,
  dispersi bersama), dipilih dengan AIC; keduanya dilaporkan.
- Risk loading prinsip deviasi standar tingkat portofolio: premi = E[S] + α·SD[S], α = 0,1.
  SD[S] empiris (antar tahun, memuat korelasi antar kab/kota) dan dari simulasi model
  frekuensi (kab/kota saling bebas → cenderung meremehkan risiko portofolio).
- Sensitivitas: TVaR 95% − E[S] dari simulasi. Ketidakpastian premi: bootstrap tahun (2.000).
Premi adalah ilustrasi atas data publik, bukan harga pasar.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import minimize_scalar

AKAR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(AKAR / "src" / "data"))
from muat import INTERIM  # noqa: E402

ALFA = 0.10
SEED = 42
SIM = 10_000
B = 2000
NAMA = {"T1": "T1 hujan 3 hari", "LR": "Regresi logistik", "T2B": "T2-B ambang adaptif", "T3": "T3 LightGBM"}


def aic_poisson(n: pd.DataFrame) -> tuple[float, pd.Series]:
    mu = n.groupby("kode_kab")["bayar"].transform("mean").clip(lower=1e-9)
    ll = stats.poisson.logpmf(n["bayar"], mu).sum()
    return 2 * n["kode_kab"].nunique() - 2 * ll, mu


def aic_negbin(n: pd.DataFrame) -> tuple[float, float]:
    mu = n.groupby("kode_kab")["bayar"].transform("mean").clip(lower=1e-9).to_numpy()
    y = n["bayar"].to_numpy()

    def nll(log_r):
        r = np.exp(log_r)
        return -stats.nbinom.logpmf(y, r, r / (r + mu)).sum()
    opt = minimize_scalar(nll, bounds=(-5, 10), method="bounded")
    return 2 * (n["kode_kab"].nunique() + 1) + 2 * opt.fun, float(np.exp(opt.x))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    p = pd.read_parquet(INTERIM / "hasil_loyo_perkab.parquet").reset_index()
    u = pd.read_parquet(INTERIM / "hasil_uji_perkab.parquet").reset_index()
    rng = np.random.default_rng(SEED)
    baris = []
    for m in ("T1", "LR", "T2B", "T3"):
        n = p[p["model"] == m][["kode_kab", "tahun", "bayar", "TP"]]
        s = n.groupby("tahun")["bayar"].sum()                 # payout portofolio per tahun
        tp = n.groupby("tahun")["TP"].sum()
        e, sd = s.mean(), s.std(ddof=1)
        aic_p, mu = aic_poisson(n)
        aic_nb, r = aic_negbin(n)
        mu_k = n.groupby("kode_kab")["bayar"].mean().to_numpy()
        if aic_nb < aic_p:
            sim = rng.negative_binomial(r, r / (r + mu_k), size=(SIM, len(mu_k))).sum(axis=1)
            model = f"Binomial Negatif (r = {r:.1f})"
        else:
            sim = rng.poisson(mu_k, size=(SIM, len(mu_k))).sum(axis=1)
            model = "Poisson"
        var95 = np.quantile(sim, 0.95)
        tvar95 = sim[sim >= var95].mean()
        bs = [s.sample(len(s), replace=True, random_state=int(rng.integers(1e9))) for _ in range(B)]
        prem_bs = np.array([b.mean() + ALFA * b.std(ddof=1) for b in bs])
        uji = u[u["model"] == m][["bayar", "TP"]].sum()
        baris.append({
            "model": NAMA[m], "E_bayar_per_tahun": e, "SD_empiris": sd, "SD_simulasi": sim.std(),
            "premi_SD_empiris": e + ALFA * sd, "premi_CI_bawah": np.quantile(prem_bs, 0.025),
            "premi_CI_atas": np.quantile(prem_bs, 0.975), "loading_TVaR95_simulasi": tvar95 - sim.mean(),
            "model_frekuensi": model, "AIC_Poisson": aic_p, "AIC_NegBin": aic_nb,
            "bayar_tepat_per_tahun": tp.mean(), "premi_per_bayar_tepat": (e + ALFA * sd) / tp.mean(),
            "bayar_uji_per_tahun": uji["bayar"] / 3, "bayar_uji_tepat_per_tahun": uji["TP"] / 3,
        })
    t = pd.DataFrame(baris)
    t.round(3).to_csv(AKAR / "outputs" / "tables" / "pricing.csv", index=False)

    L = ["# Pricing ilustratif (Fase 8)", "",
         "Dibuat oleh `src/pricing/premi.py`. Satuan: payout 1 per episode pemicu; portofolio 312 kab/kota. Dasar harga = pemicu OOF LOYO di tahun pengembangan (7 tahun); data uji hanya pembanding. **Ilustrasi atas data publik, bukan harga pasar.** Dengan 7 tahun, ukuran ekor sangat tidak stabil.", "",
         "| Model | E[bayar]/tahun | SD antar tahun | Premi E + 0,1·SD (CI bootstrap) | Loading TVaR 95% (simulasi) | Model frekuensi | Bayar tepat/tahun | Premi per bayar tepat | Bayar uji/tahun (tepat) |",
         "|---|---|---|---|---|---|---|---|---|"]
    for _, r in t.iterrows():
        L.append(f"| {r.model} | {r.E_bayar_per_tahun:.0f} | {r.SD_empiris:.0f} | {r.premi_SD_empiris:.0f} ({r.premi_CI_bawah:.0f}–{r.premi_CI_atas:.0f}) | "
                 f"{r.loading_TVaR95_simulasi:.0f} | {r.model_frekuensi} | {r.bayar_tepat_per_tahun:.0f} | {r.premi_per_bayar_tepat:.2f} | "
                 f"{r.bayar_uji_per_tahun:.0f} ({r.bayar_uji_tepat_per_tahun:.0f}) |")
    L += ["", "Catatan:",
          "- E[bayar] hampir sama antar model karena semua dikalibrasi ke anggaran yang sama (A2); perbedaan harga yang bermakna ada di **premi per bayar tepat**, yaitu berapa satuan premi yang dibutuhkan untuk satu pembayaran yang mengenai episode berdampak.",
          "- SD simulasi menganggap kab/kota saling bebas, jadi lebih kecil daripada SD empiris yang memuat korelasi hujan antar wilayah; premi utama memakai SD empiris.",
          "- Bayar nyata di tahun uji per tahun lebih tinggi daripada E[bayar] pengembangan (lihat `outputs/hasil_uji.md`)."]
    (AKAR / "outputs" / "pricing.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
