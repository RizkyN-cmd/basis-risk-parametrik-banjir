"""Spatial CV (uji transfer, sekunder) dan penilaian H3 di data pengembangan.

    python src/models/spasial.py

Leave-one-island-group-out (6 blok). Model dilatih di 5 kelompok lain (semua tahun
pengembangan). Kab/kota di kelompok uji diperlakukan sebagai wilayah baru (A5, A7): Z = 0,
anggaran k = λ̄ dari kelompok latih, ambang dari sebaran skor/hujan kab/kota itu sendiri
di tahun pengembangan, tanpa label. T2-B tidak dijalankan di spatial CV (H3 hanya butuh T1
dan T3; dicatat di log). Regresi logistik memakai C = 0,1 (pilihan mayoritas LOYO); T3
memakai konfigurasi tetap (t3_lgbm.PARAM_TETAP).

H3 (analysis_plan butir 14): selisih keunggulan (T1 − T3) LOYO vs spatial CV, dan tersil
laju episode terendah vs tertinggi; CI bootstrap klaster per kab/kota (2.000 ulangan).
Keluaran: outputs/tables/spasial_dev.csv, outputs/tables/h3_dev.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

AKAR = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(AKAR / "src" / "data"), str(AKAR / "src" / "models")]
from kerangka import anggaran_kredibilitas, batas_bayar  # noqa: E402
from loyo import (SEED, _fit_lr, _nilai_perkab, ambang_per_kab, catat_log, muat_data,  # noqa: E402
                  pemicu_dengan_ambang)
from muat import INTERIM, TAHUN_DEV  # noqa: E402
from t3_lgbm import oof_tetap  # noqa: E402

SESOI = 0.10
B = 2000


def main() -> None:
    x, ep, kab = muat_data()
    pulau = pd.read_csv(AKAR / "data" / "processed" / "kabkota.csv", dtype=str).set_index("kode")["kelompok_pulau"]
    x["pulau"] = x["kode_kab"].map(pulau)
    ep["pulau"] = ep["kode_kab"].map(pulau)

    x["skor_t3"] = oof_tetap(x, "pulau")
    x["skor_lr"] = np.nan
    for g in sorted(x["pulau"].unique()):
        msk = x["pulau"] == g
        x.loc[msk, "skor_lr"] = _fit_lr(x[~msk], 0.1)(x[msk])

    n_th = len(TAHUN_DEV)
    perkab = {}
    for model, kolom in (("T1", "h3"), ("LR", "skor_lr"), ("T3", "skor_t3")):
        hasil = []
        for g in sorted(x["pulau"].unique()):
            kab_g = sorted(x.loc[x["pulau"] == g, "kode_kab"].unique())
            n_latih = ep[ep["pulau"] != g].groupby("kode_kab").size().reindex(
                [k for k in kab if pulau[k] != g], fill_value=0)
            lam = float((n_latih / n_th).mean())          # Z = 0: semua kab/kota uji memakai λ̄
            k = {r: lam for r in kab_g}
            batas = {r: batas_bayar(lam) for r in kab_g}
            xg = x[x["pulau"] == g]
            tau = ambang_per_kab(xg, kolom, k, batas, n_th)
            p = pemicu_dengan_ambang(xg, kolom, tau, batas)
            hasil.append(_nilai_perkab(p, ep[ep["pulau"] == g], kab_g)["perkab"])
        perkab[model] = pd.concat(hasil)

    def missed(per):
        return 1 - per["TP"].sum() / per["N"].sum()

    baris = []
    for g in [*sorted(x["pulau"].unique()), "Semua"]:
        sel = kab if g == "Semua" else [k for k in kab if pulau[k] == g]
        r = dict(kelompok=g, kab=len(sel))
        for mdl, per in perkab.items():
            r[f"missed_{mdl}"] = round(missed(per.loc[sel]), 4)
        baris.append(r)
    t = pd.DataFrame(baris)
    t.to_csv(AKAR / "outputs" / "tables" / "spasial_dev.csv", index=False)

    # ---- H3 ----
    loyo = pd.read_parquet(INTERIM / "hasil_loyo_perkab.parquet")
    lo = {m: loyo.xs(m, level="model").groupby(level="kode_kab")[["N", "TP"]].sum().reindex(kab)
          for m in ("T1", "T3")}
    sp = {m: perkab[m][["N", "TP"]].reindex(kab) for m in ("T1", "T3")}
    laju = ep.groupby("kode_kab").size().reindex(kab) / n_th
    tersil = pd.qcut(laju.rank(method="first"), 3, labels=["rendah", "sedang", "tinggi"])

    def unggul(d, idx):
        a, b = d["T1"].loc[idx], d["T3"].loc[idx]
        return (1 - a["TP"].sum() / a["N"].sum()) - (1 - b["TP"].sum() / b["N"].sum())

    rng = np.random.default_rng(SEED)
    kab_arr = np.array(kab)
    stat = {
        "unggul_T3_LOYO": lambda i: unggul(lo, i),
        "unggul_T3_spasial": lambda i: unggul(sp, i),
        "H3a: LOYO − spasial": lambda i: unggul(lo, i) - unggul(sp, i),
    }
    rendah, tinggi = kab_arr[tersil == "rendah"], kab_arr[tersil == "tinggi"]
    hasil = []
    for nama, f in stat.items():
        est = f(kab_arr)
        bs = [f(rng.choice(kab_arr, len(kab_arr))) for _ in range(B)]
        hasil.append(dict(ukuran=nama, estimasi=est, ci_bawah=np.quantile(bs, 0.025), ci_atas=np.quantile(bs, 0.975)))
    est = unggul(lo, tinggi) - unggul(lo, rendah)
    bs = [unggul(lo, rng.choice(tinggi, len(tinggi))) - unggul(lo, rng.choice(rendah, len(rendah))) for _ in range(B)]
    hasil.append(dict(ukuran="H3b: tersil tinggi − rendah (LOYO)", estimasi=est,
                      ci_bawah=np.quantile(bs, 0.025), ci_atas=np.quantile(bs, 0.975)))
    h = pd.DataFrame(hasil)

    def putus(r):
        if not r["ukuran"].startswith("H3"):
            return ""
        if r["ci_bawah"] > 0 and r["estimasi"] >= SESOI:
            return "mendukung"
        if r["ci_bawah"] > -SESOI and r["ci_atas"] < SESOI:
            return "tidak berarti"
        return "tidak meyakinkan"
    h["status"] = h.apply(putus, axis=1)
    h.round(4).to_csv(AKAR / "outputs" / "tables" / "h3_dev.csv", index=False)
    catat_log([dict(model="spatial CV + H3", rincian="leave-one-island-group-out; T2-B tidak dijalankan; LR C=0,1; "
                                                     "T3 konfigurasi tetap; Z=0, k=λ̄ kelompok latih")])
    sys.stdout.reconfigure(encoding="utf-8")
    print(t.to_string(index=False)); print(); print(h.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
