"""Fase 6: T3 LightGBM dengan tuning bersarang, skor out-of-fold LOYO (analysis_plan butir 5).

    python src/models/t3_lgbm.py

Lipatan luar: satu tahun pengembangan ditahan. Lipatan dalam: 3 blok tahun (2 tahun per
blok) dari 6 tahun sisa; kriteria PR-AUC; early stopping 100 ronde. Model luar dilatih di 6
tahun dengan konfigurasi terbaik dan jumlah pohon = rata-rata iterasi terbaik lipatan dalam.
Keluaran: data/interim/oof_t3.parquet (kode_kab, tanggal, skor_t3), log di outputs/log_eksperimen.csv,
pilihan hiperparameter di outputs/tables/t3_tuning.csv. Data uji tidak disentuh.
"""
from __future__ import annotations

import itertools
import sys
import time
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

AKAR = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(AKAR / "src" / "data"), str(AKAR / "src" / "models")]
from loyo import SEED, blok_dalam, catat_log, muat_data  # noqa: E402
from muat import INTERIM, TAHUN_DEV  # noqa: E402

FITUR = ["h1", "h3", "h7", "h14", "maks1_7", "maks3_4", "awal_4_30", "api", "h3_pctl", "h3_rasio_p99",
         "bulan", "musim_hujan", "doy_sin", "doy_cos"]
MONOTON = [1] * 10 + [0] * 4
KISI = [dict(num_leaves=nl, learning_rate=lr, min_child_samples=mc)
        for nl, lr, mc in itertools.product((15, 63), (0.03, 0.1), (100, 500))]
TETAP = dict(objective="binary", metric="average_precision", feature_fraction=0.8, bagging_fraction=0.8, bagging_freq=1,
             monotone_constraints=MONOTON, monotone_constraints_method="advanced",
             seed=SEED, deterministic=True, verbose=-1, n_jobs=-1)


def latih(xa: pd.DataFrame, param: dict, n_pohon: int, xv: pd.DataFrame | None = None):
    spw = float((xa["y"] == 0).sum() / max((xa["y"] == 1).sum(), 1))
    p = TETAP | param | dict(scale_pos_weight=spw)
    da = lgb.Dataset(xa[FITUR], xa["y"])
    if xv is None:
        return lgb.train(p, da, num_boost_round=n_pohon)
    dv = lgb.Dataset(xv[FITUR], xv["y"], reference=da)
    return lgb.train(p, da, num_boost_round=n_pohon, valid_sets=[dv],
                     callbacks=[lgb.early_stopping(100, verbose=False)])


def main() -> None:
    t0 = time.time()
    x, ep, kab = muat_data()
    skor = pd.Series(np.nan, index=x.index)
    catatan = []
    for y in TAHUN_DEV:
        latih_th = [t for t in TAHUN_DEV if t != y]
        hasil = []
        for j, param in enumerate(KISI):
            ap, it = [], []
            for blok in blok_dalam(latih_th):
                a = x["tahun"].isin([t for t in latih_th if t not in blok])
                b = x["tahun"].isin(blok)
                m = latih(x[a], param, 2000, x[b])
                ap.append(average_precision_score(x.loc[b, "y"], m.predict(x.loc[b, FITUR], num_iteration=m.best_iteration)))
                it.append(m.best_iteration)
            hasil.append(dict(tahun_luar=y, konfigurasi=j, **param, pr_auc_dalam=np.mean(ap), iterasi=int(np.mean(it))))
            print(f"[{time.time() - t0:5.0f}s] luar {y} konfigurasi {j}: PR-AUC dalam {np.mean(ap):.4f}, iterasi {int(np.mean(it))}", flush=True)
        h = pd.DataFrame(hasil)
        # terbaik; seri (selisih < 1e-4) → lebih sederhana: num_leaves kecil, min_child besar
        h["_urut"] = list(zip(-h["pr_auc_dalam"].round(4), h["num_leaves"], -h["min_child_samples"]))
        best = h.sort_values("_urut").iloc[0]
        param = dict(num_leaves=int(best.num_leaves), learning_rate=float(best.learning_rate),
                     min_child_samples=int(best.min_child_samples))
        msk = x["tahun"] == y
        m = latih(x[~msk], param, max(int(best.iterasi), 10))
        skor[msk] = m.predict(x.loc[msk, FITUR])
        catatan.append(h.drop(columns="_urut").assign(terpilih=lambda d: d["konfigurasi"] == best.konfigurasi))
    out = x[["kode_kab", "tanggal"]].assign(skor_t3=skor.to_numpy())
    out.to_parquet(INTERIM / "oof_t3.parquet", index=False)
    tun = pd.concat(catatan)
    tun.round(5).to_csv(AKAR / "outputs" / "tables" / "t3_tuning.csv", index=False)
    pilih = tun[tun["terpilih"]][["tahun_luar", "num_leaves", "learning_rate", "min_child_samples", "iterasi"]]
    catat_log([dict(model="T3 LightGBM", rincian=f"tuning bersarang selesai {time.time() - t0:.0f} detik; "
                                                  f"terpilih {pilih.to_dict('records')}")])
    print("selesai", f"{time.time() - t0:.0f} detik")


if __name__ == "__main__":
    main()


# Konfigurasi tetap untuk spatial CV dan sensitivitas: pilihan mayoritas tuning LOYO
# (outputs/tables/t3_tuning.csv: num_leaves 63, learning_rate 0,03, min_child_samples 100,
# median iterasi ±100). Dicatat di log eksperimen; tidak dituning ulang per skenario.
PARAM_TETAP = dict(num_leaves=63, learning_rate=0.03, min_child_samples=100)
POHON_TETAP = 100


def oof_tetap(x: pd.DataFrame, kolom_lipatan: str = "tahun") -> pd.Series:
    """Skor out-of-fold dengan konfigurasi tetap; lipatan = nilai unik `kolom_lipatan`."""
    skor = pd.Series(np.nan, index=x.index)
    for g in sorted(x[kolom_lipatan].unique()):
        msk = x[kolom_lipatan] == g
        m = latih(x[~msk], PARAM_TETAP, POHON_TETAP)
        skor[msk] = m.predict(x.loc[msk, FITUR])
    return skor
