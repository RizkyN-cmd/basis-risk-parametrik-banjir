"""Fase 6: evaluasi leave-one-year-out (LOYO) di data pengembangan.

    python src/models/loyo.py            # T1, regresi logistik, T2-B, acak, oracle
    python src/models/loyo.py --t3       # tambah T3 dari skor OOF di data/interim/oof_t3.parquet

Satu lipatan = satu tahun pengembangan ditahan. Anggaran k_r (kredibilitas) dan ambang
dikalibrasi dari tahun latih saja; model berbasis skor memakai skor OOF tahun latih
(analysis_plan butir 4, 5, 8). Hanya kab/kota analisis utama (≥ 5 episode utama).
Data uji tidak disentuh.
"""
from __future__ import annotations

import calendar
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss
from sklearn.preprocessing import StandardScaler

AKAR = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(AKAR / "src" / "data"), str(AKAR / "src" / "models")]
from kerangka import (anggaran_kredibilitas, batas_bayar, kalibrasi_ambang, label_harian,  # noqa: E402
                      nilai, pemicu_dengan_ambang)
from muat import INTERIM, TAHUN_DEV  # noqa: E402
from target import cocokkan  # noqa: E402

SEED = 42
C_GRID = (0.01, 0.1, 1.0)
FITUR_LR = ["h3", "h7", "awal_4_30", "doy_sin", "doy_cos"]
C_LEBAR = 2.0   # T2-B, A1
LOG = AKAR / "outputs" / "log_eksperimen.csv"


class Konfig:
    """Pengaturan analisis utama; diubah hanya oleh skrip sensitivitas (analysis_plan butir 13)."""
    definisi = "utama"
    d_episode = 7          # D penggabungan episode (data episode_dev)
    d_jeda = 7             # masa jeda pemicu
    jendela = (3, 0)
    min_episode = 5        # kab/kota analisis utama; 0 = semua 514
    seragam = False        # anggaran seragam = λ̄
    tanpa_batas = False
    c_lebar = 2.0


K = Konfig()


# ---------- data ----------
def muat_data() -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    ep = pd.read_parquet(INTERIM / "episode_dev.parquet")
    ep = ep[(ep["definisi"] == K.definisi) & (ep["D"] == K.d_episode)].copy()
    if K.min_episode > 0:
        # populasi analisis utama selalu dari definisi utama, D = 7 (analysis_plan butir 4)
        ep_u = pd.read_parquet(INTERIM / "episode_dev.parquet")
        per_kab = ep_u[(ep_u["definisi"] == "utama") & (ep_u["D"] == 7)].groupby("kode_kab").size()
        kab = sorted(per_kab[per_kab >= K.min_episode].index)
    else:
        kab = sorted(pd.read_csv(AKAR / "data" / "processed" / "kabkota.csv", dtype=str)["kode"])
    x = pd.read_parquet(INTERIM / "fitur_dev.parquet")
    x = x[x["kode_kab"].isin(kab)].sort_values(["kode_kab", "tanggal"]).reset_index(drop=True)
    x["tahun"] = x["tanggal"].dt.year
    ep = ep[ep["kode_kab"].isin(kab)].copy()
    ep["tahun"] = ep["mulai"].dt.year
    x["y"] = label_harian(x, ep, K.jendela)
    return x, ep, kab


def anggaran_lipatan(ep: pd.DataFrame, kab: list[str], tahun_latih: list[int]):
    n = ep[ep["tahun"].isin(tahun_latih)].groupby("kode_kab").size().reindex(kab, fill_value=0)
    k, lam, z = anggaran_kredibilitas(n, len(tahun_latih))
    if K.seragam:
        k = pd.Series(lam, index=k.index)
    batas = {r: (None if K.tanpa_batas else batas_bayar(v)) for r, v in k.items()}
    return k.to_dict(), batas, lam, z


def ambang_per_kab(x: pd.DataFrame, kolom: str, k: dict, batas: dict, n_tahun: int,
                   skala: float = 1.0) -> dict:
    tau = {}
    for kode, g in x.groupby("kode_kab", sort=False):
        tau[kode] = kalibrasi_ambang(g["tanggal"].to_numpy(), g[kolom].to_numpy(), k[kode] * skala,
                                     n_tahun, batas[kode], d=K.d_jeda)
    return tau


# ---------- skor OOF ----------
def _fit_lr(xl: pd.DataFrame, c: float):
    sk = StandardScaler().fit(xl[FITUR_LR])
    m = LogisticRegression(C=c, class_weight="balanced", max_iter=1000)
    m.fit(sk.transform(xl[FITUR_LR]), xl["y"])
    return lambda xx: m.predict_proba(sk.transform(xx[FITUR_LR]))[:, 1]


def blok_dalam(tahun_latih: list[int]) -> list[list[int]]:
    t = sorted(tahun_latih)
    return [t[i:i + 2] for i in range(0, len(t), 2)]


def oof_lr(x: pd.DataFrame) -> tuple[pd.Series, dict]:
    skor = pd.Series(np.nan, index=x.index)
    pilih = {}
    for y in TAHUN_DEV:
        latih = [t for t in TAHUN_DEV if t != y]
        hasil = {}
        for c in C_GRID:
            ap = []
            for blok in blok_dalam(latih):
                a = x["tahun"].isin([t for t in latih if t not in blok])
                b = x["tahun"].isin(blok)
                ap.append(average_precision_score(x.loc[b, "y"], _fit_lr(x[a], c)(x[b])))
            hasil[c] = np.mean(ap)
        c_best = max(hasil, key=lambda c: (round(hasil[c], 6), -c))
        pilih[y] = c_best
        msk = x["tahun"] == y
        skor[msk] = _fit_lr(x[~msk], c_best)(x[msk])
    return skor, pilih


# ---------- evaluasi skor generik ----------
def evaluasi_skor(x: pd.DataFrame, ep: pd.DataFrame, kab: list[str], kolom: str) -> list[dict]:
    baris = []
    for y in TAHUN_DEV:
        latih = [t for t in TAHUN_DEV if t != y]
        k, batas, lam, z = anggaran_lipatan(ep, kab, latih)
        xl = x[x["tahun"].isin(latih)]
        tau = ambang_per_kab(xl, kolom, k, batas, len(latih))
        xy = x[x["tahun"] == y]
        p = pemicu_dengan_ambang(xy, kolom, tau, batas, d=K.d_jeda)
        baris.append(dict(tahun=y, **_nilai_perkab(p, ep[ep["tahun"] == y], kab)))
    return baris


def _nilai_perkab(p: pd.DataFrame, e: pd.DataFrame, kab: list[str]) -> dict:
    e_ok, p_ok = cocokkan(p, e, K.jendela)
    e = e.assign(ok=e_ok.to_numpy())
    p = p.assign(ok=p_ok.to_numpy())
    per = pd.DataFrame({"N": e.groupby("kode_kab").size(), "TP": e.groupby("kode_kab")["ok"].sum(),
                        "bayar": p.groupby("kode_kab").size(), "FP": (~p["ok"]).groupby(p["kode_kab"]).sum()}
                       ).reindex(kab).fillna(0).astype(int)
    return {"perkab": per}


# ---------- T2-B ----------
def t2b_lipatan(x: pd.DataFrame, ep: pd.DataFrame, kab: list[str], y: int, c_lebar: float | None = None):
    c_lebar = K.c_lebar if c_lebar is None else c_lebar
    latih = [t for t in TAHUN_DEV if t != y]
    k, batas, lam, z = anggaran_lipatan(ep, kab, latih)
    xl = x[x["tahun"].isin(latih)].copy()
    # tersil kondisi awal per kab/kota dari tahun latih (tanpa label)
    q = xl.groupby("kode_kab")["awal_4_30"].quantile([1 / 3, 2 / 3]).unstack()
    def sel(df):
        lo = df["kode_kab"].map(q[1 / 3]); hi = df["kode_kab"].map(q[2 / 3])
        a = np.where(df["awal_4_30"] <= lo, 0, np.where(df["awal_4_30"] <= hi, 1, 2))
        return a
    xl["a"] = sel(xl)
    X = pd.DataFrame({"lh3": np.log1p(xl["h3"]), "m": xl["musim_hujan"],
                      "a1": (xl["a"] == 1).astype(int), "a2": (xl["a"] == 2).astype(int)})
    m = LogisticRegression(C=1e6, max_iter=1000).fit(X, xl["y"])
    b0 = m.intercept_[0]; b1, bm, ba1, ba2 = m.coef_[0]
    if b1 <= 0:
        raise ValueError(f"T2-B lipatan {y}: koefisien hujan tidak positif")
    batas_bawah = ambang_per_kab(xl, "h3", k, batas, len(latih), skala=c_lebar)       # frekuensi c×k → mm rendah
    batas_atas = ambang_per_kab(xl, "h3", k, batas, len(latih), skala=1 / c_lebar)    # frekuensi k/c → mm tinggi

    def tau_mm(df, kode, s):
        off = b0 + bm * df["musim_hujan"].to_numpy() + ba1 * (df["a"].to_numpy() == 1) + ba2 * (df["a"].to_numpy() == 2)
        mm = np.expm1((s - off) / b1)
        return np.clip(mm, batas_bawah[kode], batas_atas[kode])

    xy = x[x["tahun"] == y].copy()
    xy["a"] = sel(xy)
    keluar_tau, tabel = [], []
    for kode in kab:
        gl = xl[xl["kode_kab"] == kode].sort_values("tanggal")
        t = gl["tanggal"].to_numpy(); h = gl["h3"].to_numpy()
        lo, hi = -20.0, 20.0
        from kerangka import hari_pemicu
        target = k[kode] * len(latih)
        for _ in range(40):
            mid = (lo + hi) / 2
            n = len(hari_pemicu(t, h >= tau_mm(gl, kode, mid), batas[kode], K.d_jeda))
            if n > target:
                lo = mid
            else:
                hi = mid
        cand = [(abs(len(hari_pemicu(t, h >= tau_mm(gl, kode, s), batas[kode], K.d_jeda)) - target), -s, s) for s in (lo, hi)]
        s_best = min(cand)[2]
        gy = xy[xy["kode_kab"] == kode]
        keluar_tau.append(pd.Series(tau_mm(gy, kode, s_best), index=gy.index))
        for mm_ in (0, 1):
            for aa in (0, 1, 2):
                dd = pd.DataFrame({"musim_hujan": [mm_], "a": [aa]})
                tabel.append(dict(tahun=y, kode_kab=kode, musim_hujan=mm_, kondisi_awal=aa,
                                  ambang_mm=float(tau_mm(dd, kode, s_best)[0])))
    xy["tau"] = pd.concat(keluar_tau)
    p = pemicu_dengan_ambang(xy[["kode_kab", "tanggal", "h3", "tau"]], "h3", {}, batas, d=K.d_jeda)
    return _nilai_perkab(p, ep[ep["tahun"] == y], kab), pd.DataFrame(tabel), (b0, b1, bm, ba1, ba2)


# ---------- pembanding ----------
def acak_oracle(ep: pd.DataFrame, kab: list[str], ulangan: int = 1000) -> tuple[dict, dict]:
    rng = np.random.default_rng(SEED)
    p_list, n_tot, oracle_tp = [], 0, 0
    for y in TAHUN_DEV:
        latih = [t for t in TAHUN_DEV if t != y]
        k, batas, _, _ = anggaran_lipatan(ep, kab, latih)
        e = ep[ep["tahun"] == y]
        w = (e["akhir"] - e["mulai"]).dt.days + K.jendela[0] + K.jendela[1] + 1   # panjang jendela pencocokan
        hari_tahun = 366 if calendar.isleap(y) else 365
        kk = e["kode_kab"].map(k).to_numpy()
        p_list.append(1 - np.exp(-kk * w.to_numpy() / hari_tahun))   # pemicu Poisson(k_r) seragam dalam tahun
        n_tot += len(e)
        per = e.groupby("kode_kab").size()
        oracle_tp += int(sum(min(n, max(1, round(k[r]))) for r, n in per.items()))
    p = np.concatenate(p_list)
    sim = rng.random((ulangan, len(p))) < p
    missed = 1 - sim.sum(axis=1) / n_tot
    return ({"missed": float(missed.mean()), "missed_p2_5": float(np.quantile(missed, 0.025)),
             "missed_p97_5": float(np.quantile(missed, 0.975)), "N": n_tot},
            {"missed": 1 - oracle_tp / n_tot, "N": n_tot})


# ---------- ringkasan ----------
def ringkas(nama: str, baris: list[dict]) -> dict:
    per = pd.concat([b["perkab"].assign(tahun=b["tahun"]) for b in baris])
    s = per[["N", "TP", "FP", "bayar"]].sum()
    tot = per.groupby(level=0)[["N", "TP"]].sum()
    tot = tot[tot["N"] > 0]
    return dict(model=nama, N=int(s.N), TP=int(s.TP), FP=int(s.FP), bayar=int(s.bayar),
                missed=1 - s.TP / s.N, false_share=s.FP / (s.TP + s.FP) if (s.TP + s.FP) else np.nan,
                missed_macro=float((1 - tot["TP"] / tot["N"]).mean())), per


def catat_log(baris: list[dict]) -> None:
    df = pd.DataFrame(baris)
    df.insert(0, "waktu", datetime.now().isoformat(timespec="seconds"))
    df.to_csv(LOG, mode="a", header=not LOG.exists(), index=False)


def main(dengan_t3: bool = False) -> None:
    t0 = time.time()
    x, ep, kab = muat_data()
    hasil, perkab, log = [], {}, []

    # T1
    r, per = ringkas("T1 h3", evaluasi_skor(x, ep, kab, "h3")); hasil.append(r); perkab["T1"] = per
    # T1 sensitivitas indeks h1
    r, _ = ringkas("T1 h1 (sensitivitas)", evaluasi_skor(x, ep, kab, "h1")); hasil.append(r)

    # Regresi logistik
    x["skor_lr"], c_pilih = oof_lr(x)
    r, per = ringkas("Regresi logistik", evaluasi_skor(x, ep, kab, "skor_lr")); perkab["LR"] = per
    r.update(pr_auc=average_precision_score(x["y"], x["skor_lr"]), brier=brier_score_loss(x["y"], x["skor_lr"]))
    hasil.append(r)
    log.append(dict(model="Regresi logistik", rincian=f"C terpilih per lipatan {c_pilih}"))

    # T2-B
    baris, tabel, koef = [], [], {}
    for y in TAHUN_DEV:
        b, tb, kf = t2b_lipatan(x, ep, kab, y)
        baris.append(dict(tahun=y, **b)); tabel.append(tb); koef[y] = [round(float(v), 3) for v in kf]
    r, per = ringkas("T2-B ambang adaptif", baris); hasil.append(r); perkab["T2B"] = per
    pd.concat(tabel).to_parquet(INTERIM / "t2b_ambang_loyo.parquet", index=False)
    log.append(dict(model="T2-B", rincian=f"koefisien (b0, b1 log1p h3, musim, awal normal, awal basah) per lipatan {koef}"))

    # T3 (opsional)
    if dengan_t3:
        oof = pd.read_parquet(INTERIM / "oof_t3.parquet")
        x = x.merge(oof[["kode_kab", "tanggal", "skor_t3"]], on=["kode_kab", "tanggal"], how="left")
        if x["skor_t3"].isna().any():
            raise ValueError("skor OOF T3 tidak lengkap")
        r, per = ringkas("T3 LightGBM", evaluasi_skor(x, ep, kab, "skor_t3")); perkab["T3"] = per
        r.update(pr_auc=average_precision_score(x["y"], x["skor_t3"]), brier=brier_score_loss(x["y"], x["skor_t3"]))
        hasil.append(r)

    acak, oracle = acak_oracle(ep, kab)
    hasil.append(dict(model="Acak (anggaran sama)", N=acak["N"], missed=acak["missed"],
                      catatan=f"95% sebaran simulasi {acak['missed_p2_5']:.3f}–{acak['missed_p97_5']:.3f}"))
    hasil.append(dict(model="Oracle (batas bawah)", N=oracle["N"], missed=oracle["missed"]))

    t = pd.DataFrame(hasil)
    keluar = AKAR / "outputs" / "tables" / "hasil_loyo_dev.csv"
    t.round(4).to_csv(keluar, index=False)
    pd.concat({k: v for k, v in perkab.items()}, names=["model", "kode_kab"]).to_parquet(INTERIM / "hasil_loyo_perkab.parquet")
    log.append(dict(model="ringkasan LOYO", rincian=f"{len(kab)} kab/kota, {len(ep)} episode, {time.time() - t0:.0f} detik"))
    catat_log(log)
    sys.stdout.reconfigure(encoding="utf-8")
    print(t.round(3).to_string(index=False))


if __name__ == "__main__":
    main(dengan_t3="--t3" in sys.argv)
