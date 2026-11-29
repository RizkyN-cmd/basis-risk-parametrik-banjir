"""Model final dan evaluasi data uji akhir 2023–2025 (analysis_plan butir 4, 5, 14). Dipakai sekali.

    python src/models/uji_akhir.py --kering   # uji coba: tahun dev 2022 sebagai pengganti data uji (bukan hasil)
    python src/models/uji_akhir.py --uji      # membuka data uji (sekali; catat di deviation_log)

Model final dilatih di semua tahun pengembangan:
- T1: ambang h3 per kab/kota dari hujan semua tahun dev, anggaran k_r dari semua tahun dev.
- Regresi logistik: C = 0,1 (pilihan mayoritas LOYO); ambang dari skor OOF LOYO (A4).
- T3: konfigurasi mayoritas tuning bersarang (63 daun, 0,03, min_child 100, 100 pohon);
  ambang dari skor OOF bersarang (data/interim/oof_t3.parquet).
- T2-B: koefisien, tersil kondisi awal, batas ½×–2× frekuensi T1, dan s_r dari semua tahun dev.
Populasi: 312 kab/kota analisis utama (didefinisikan dari data dev). Episode uji dibentuk
dengan aturan yang sama (Rob keluar, duplikat persis dibuang, jumlah per kab/kota-hari,
ambang BNPB a–c, D = 7). H1/H2: bootstrap klaster per kab/kota, 2.000 ulangan, SESOI 10 pp.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

AKAR = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(AKAR / "src" / "data"), str(AKAR / "src" / "models"), str(AKAR / "src" / "features")]
import loyo  # noqa: E402
from dampak import KOLOM_DAMPAK, SUBTIPE_UTAMA  # noqa: E402
from fitur import fitur_deret  # noqa: E402
from kerangka import pemicu_dengan_ambang  # noqa: E402
from muat import BERKAS_UJI, INTERIM, TAHUN_DEV, TAHUN_UJI, muat_dibi_dev, muat_dibi_uji  # noqa: E402
from t3_lgbm import FITUR, latih  # noqa: E402
from target import episode_dari_hari, hari_memenuhi  # noqa: E402

SESOI = 0.10
B = 2000
TAHUN_EVAL = 9999            # penanda baris evaluasi agar fungsi LOYO memakai semua tahun dev sebagai latih
PARAM_FINAL = dict(num_leaves=63, learning_rate=0.03, min_child_samples=100)
POHON_FINAL = 100
C_FINAL = 0.1


def episode_dari_dibi(d: pd.DataFrame, kab: list[str]) -> pd.DataFrame:
    d = d[d["nama_kejadian"].isin(SUBTIPE_UTAMA)].copy()
    kunci = [c for c in d.columns if c not in ("id", "berkas_sumber")]
    d = d[~d.duplicated(subset=kunci)]
    harian = d.groupby(["kode_kab", "dt"])[KOLOM_DAMPAK].sum().reset_index().rename(columns={"dt": "tanggal"})
    harian["tanggal"] = harian["tanggal"].astype("datetime64[ns]")
    hari = harian.loc[hari_memenuhi(harian, "utama"), ["kode_kab", "tanggal"]]
    ep = episode_dari_hari(hari, 7)
    return ep[ep["kode_kab"].isin(kab)].reset_index(drop=True)


def fitur_eval(tahun: list[int], kab: list[str], x_dev: pd.DataFrame) -> pd.DataFrame:
    h = pd.read_parquet(INTERIM / "hujan_imerg_late.parquet")
    w = h.pivot(index="tanggal", columns="kode", values="hujan_mm").sort_index().astype("float64")[kab]
    f = fitur_deret(w)
    hari = w.index[w.index.year.isin(tahun)]
    x = None
    for nama, df in f.items():
        s = df.loc[hari].stack().rename(nama)
        x = s.to_frame() if x is None else x.join(s)
    x = x.rename_axis(["tanggal", "kode_kab"]).reset_index()
    # fitur relatif terhadap klimatologi tahun pengembangan
    ref = x_dev.groupby("kode_kab")["h3"]
    p99 = ref.quantile(0.99)
    srt = {k: np.sort(v.to_numpy()) for k, v in ref}
    x["h3_pctl"] = [np.searchsorted(srt[k], v, side="right") / len(srt[k]) for k, v in zip(x["kode_kab"], x["h3"])]
    x["h3_rasio_p99"] = x["h3"] / x["kode_kab"].map(p99)
    x["bulan"] = x["tanggal"].dt.month.astype("int8")
    x["musim_hujan"] = x["bulan"].isin({11, 12, 1, 2, 3, 4}).astype("int8")
    doy = x["tanggal"].dt.day_of_year
    x["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
    x["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
    return x.sort_values(["kode_kab", "tanggal"]).reset_index(drop=True)


def evaluasi(mode: str) -> dict:
    x, ep, kab = loyo.muat_data()          # dev: fitur + label, 312 kab/kota, episode utama
    if mode == "kering":
        th_eval = [2022]
        dev = x[x["tahun"] != 2022].copy()   # latih tanpa 2022 agar uji coba tidak in-sample penuh
        ep_dev = ep[ep["tahun"] != 2022]
        ep_eval = episode_dari_dibi(muat_dibi_dev(), kab)
        ep_eval = ep_eval[ep_eval["mulai"].dt.year == 2022]
        cek = ep[ep["tahun"] == 2022][["kode_kab", "mulai", "akhir"]].reset_index(drop=True)
        if not cek.equals(ep_eval[["kode_kab", "mulai", "akhir"]].reset_index(drop=True)):
            raise ValueError("episode_dari_dibi tidak sama dengan episode_dev 2022")
        tahun_dev = [t for t in TAHUN_DEV if t != 2022]
    else:
        th_eval = list(TAHUN_UJI)
        dev, ep_dev, tahun_dev = x, ep, list(TAHUN_DEV)
        ep_eval = episode_dari_dibi(muat_dibi_uji(), kab)

    loyo.TAHUN_DEV = tahun_dev
    import kerangka  # noqa: F401
    xe = fitur_eval(th_eval, kab, dev)
    n_hari = xe.groupby("kode_kab").size().iloc[0]
    k, batas, lam, z = loyo.anggaran_lipatan(ep_dev, kab, tahun_dev)
    tahun_eval_n = len(th_eval)
    ep_eval = ep_eval.assign(tahun=TAHUN_EVAL)
    hasil = {}

    def catat(nama, p):
        hasil[nama] = loyo._nilai_perkab(p, ep_eval, kab)["perkab"]

    # T1
    tau = loyo.ambang_per_kab(dev, "h3", k, batas, len(tahun_dev))
    catat("T1", pemicu_dengan_ambang(xe, "h3", tau, batas))
    # Regresi logistik
    oof = dev.copy()
    oof["skor_lr"], _ = loyo.oof_lr(oof)
    tau = loyo.ambang_per_kab(oof, "skor_lr", k, batas, len(tahun_dev))
    xe["skor_lr"] = loyo._fit_lr(dev, C_FINAL)(xe)
    catat("LR", pemicu_dengan_ambang(xe, "skor_lr", tau, batas))
    # T3
    o3 = pd.read_parquet(INTERIM / "oof_t3.parquet")
    d3 = dev.merge(o3, on=["kode_kab", "tanggal"])
    tau = loyo.ambang_per_kab(d3, "skor_t3", k, batas, len(tahun_dev))
    m3 = latih(dev, PARAM_FINAL, POHON_FINAL)
    xe["skor_t3"] = m3.predict(xe[FITUR])
    catat("T3", pemicu_dengan_ambang(xe, "skor_t3", tau, batas))
    # T2-B: baris evaluasi ditandai TAHUN_EVAL, semua tahun dev sebagai latih
    gab = pd.concat([dev, xe.assign(tahun=TAHUN_EVAL, y=0)], ignore_index=True)
    nilai_t2b, tabel_t2b, koef = loyo.t2b_lipatan(gab, pd.concat([ep_dev, ep_eval]), kab, TAHUN_EVAL)
    hasil["T2B"] = nilai_t2b["perkab"]

    # Acak dan oracle
    w = (ep_eval["akhir"] - ep_eval["mulai"]).dt.days + 4
    pk = 1 - np.exp(-ep_eval["kode_kab"].map(k).to_numpy() * w.to_numpy() / 365.25)
    rng = np.random.default_rng(loyo.SEED)
    acak = 1 - (rng.random((1000, len(pk))) < pk).sum(axis=1) / len(pk)
    per_tahun = ep_eval.assign(th=ep_eval["mulai"].dt.year).groupby(["kode_kab", "th"]).size()
    oracle = 1 - sum(min(n, max(1, round(k[r]))) for (r, _), n in per_tahun.items()) / len(ep_eval)

    if mode == "uji":
        pd.concat(hasil, names=["model", "kode_kab"]).to_parquet(INTERIM / "hasil_uji_perkab.parquet")
        tabel_t2b.to_csv(AKAR / "outputs" / "tables" / "t2b_ambang_final.csv", index=False)
        m3.save_model(str(AKAR / "outputs" / "models" / "t3_final.txt"))
        json.dump({"T2B_koefisien": [float(v) for v in koef], "lambda_bar": lam, "Z": z},
                  open(AKAR / "outputs" / "models" / "final_meta.json", "w"), indent=2)
    return dict(hasil=hasil, acak=acak, oracle=oracle, kab=kab, n_hari=n_hari, tahun_eval=th_eval,
                N=len(ep_eval), anggaran=sum(k.values()) * tahun_eval_n)


def dev_oof_lr(x: pd.DataFrame) -> pd.Series:
    s, _ = loyo.oof_lr(x)
    return s


def ringkas_uji(r: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    kab = np.array(r["kab"])
    def missed(per, idx=None):
        p = per if idx is None else per.loc[idx]
        return 1 - p["TP"].sum() / p["N"].sum()
    baris = []
    for m, per in r["hasil"].items():
        s = per.sum()
        baris.append(dict(model=m, N=int(s.N), TP=int(s.TP), FP=int(s.FP), bayar=int(s.bayar),
                          missed=missed(per), false_share=s.FP / max(s.TP + s.FP, 1)))
    baris.append(dict(model="Acak", N=r["N"], missed=float(r["acak"].mean())))
    baris.append(dict(model="Oracle", N=r["N"], missed=r["oracle"]))
    t = pd.DataFrame(baris)

    rng = np.random.default_rng(loyo.SEED)
    idx_bs = [rng.choice(kab, len(kab)) for _ in range(B)]
    h = r["hasil"]
    uji = []
    for lawan in ("T3", "T2B", "LR"):
        est = missed(h["T1"]) - missed(h[lawan])
        bs = np.array([missed(h["T1"], i) - missed(h[lawan], i) for i in idx_bs])
        lo, hi = np.quantile(bs, [0.025, 0.975])
        if lo > 0 and est >= SESOI:
            st = "mendukung"
        elif lo > -SESOI and hi < SESOI:
            st = "tidak berarti"
        else:
            st = "tidak meyakinkan"
        uji.append(dict(perbandingan=f"T1 − {lawan}", selisih=est, ci_bawah=lo, ci_atas=hi, status=st))
    u = pd.DataFrame(uji)
    return t, u


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    mode = "uji" if "--uji" in sys.argv else "kering"
    if mode == "uji":
        h = hashlib.sha256(BERKAS_UJI.read_bytes()).hexdigest()
        print("SHA-256 berkas uji saat dibuka:", h)
    r = evaluasi(mode)
    t, u = ringkas_uji(r)
    print(f"mode {mode}; tahun evaluasi {r['tahun_eval']}; {len(r['kab'])} kab/kota; {r['n_hari']} hari; "
          f"episode {r['N']}; anggaran harapan {r['anggaran']:.0f}")
    print(t.round(4).to_string(index=False)); print(u.round(4).to_string(index=False))
    if mode == "uji":
        t.round(4).to_csv(AKAR / "outputs" / "tables" / "hasil_uji.csv", index=False)
        u.round(4).to_csv(AKAR / "outputs" / "tables" / "hipotesis_uji.csv", index=False)
        loyo.catat_log([dict(model="UJI AKHIR", rincian=f"dibuka {datetime.now().isoformat(timespec='seconds')}; "
                                                         f"SHA-256 {h}; hasil di outputs/tables/hasil_uji.csv")])


if __name__ == "__main__":
    main()
