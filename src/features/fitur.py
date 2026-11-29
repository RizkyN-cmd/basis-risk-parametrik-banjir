"""Fase 4: fitur hujan per kab/kota × hari, tanpa kebocoran masa depan.

    python src/features/fitur.py

Fitur hari t hanya memakai hujan sampai hari t. IMERG Late tersedia sekitar 14 jam setelah
hari UTC berakhir, jadi semua fitur Late hari t sudah bisa dihitung pada t + 1, jauh di
dalam jendela klaim 7–14 hari. Fitur berbasis IMERG Final (latensi ±3,5 bulan) TIDAK
operasional dan hanya untuk uji sensitivitas (akhiran `_final`).

Deret hujan dihitung dari seluruh arsip 2010–2025 (hanya hujan, tanpa label) agar lag di
awal tahun lengkap, lalu hanya hari tahun pengembangan yang disimpan. Persentil
klimatologi memakai hujan tahun pengembangan saja.

Keluaran: data/interim/fitur_dev.parquet, outputs/tables/fitur_daftar.csv,
outputs/tables/fitur_korelasi.csv, outputs/tables/fitur_stabilitas_pulau.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

AKAR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(AKAR / "src" / "data"))
from muat import INTERIM, TAHUN_DEV  # noqa: E402

BULAN_HUJAN = {11, 12, 1, 2, 3, 4}  # aturan kalender tetap; pola monsun terbalik di sebagian Maluku dicatat sebagai keterbatasan

DAFTAR = [
    # nama, kelompok, operasional, alasan
    ("h1", "dasar", True, "hujan hari t"),
    ("h3", "dasar", True, "akumulasi 3 hari t−2..t; dasar pemicu T1"),
    ("h7", "dasar", True, "akumulasi 7 hari"),
    ("h14", "dasar", True, "akumulasi 14 hari"),
    ("maks1_7", "dasar", True, "hujan harian maksimum 7 hari terakhir"),
    ("maks3_4", "dasar", True, "akumulasi 3 hari maksimum di [t−3, t] (ukuran gerbang)"),
    ("awal_4_30", "kondisi_awal", True, "hujan t−30..t−4 (proxy kejenuhan tanah, di luar jendela kejadian)"),
    ("api", "kondisi_awal", True, "antecedent precipitation index, peluruhan 0,9/hari, sampai t−1"),
    ("h3_pctl", "relatif", True, "persentil h3 terhadap klimatologi kab/kota sendiri (tahun dev, tanpa label)"),
    ("h3_rasio_p99", "relatif", True, "h3 dibagi persentil 99 h3 kab/kota (tahun dev)"),
    ("bulan", "musim", True, "bulan kalender"),
    ("musim_hujan", "musim", True, "1 bila bulan November–April"),
    ("doy_sin", "musim", True, "sin hari dalam tahun"),
    ("doy_cos", "musim", True, "cos hari dalam tahun"),
    ("h3_final", "sensitivitas", False, "h3 dari IMERG Final (tidak operasional)"),
    ("awal_4_30_final", "sensitivitas", False, "awal_4_30 dari IMERG Final (tidak operasional)"),
]


def fitur_deret(w: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """w: tanggal × kab/kota (harian lengkap). Semua operasi melihat ke belakang saja."""
    f = {
        "h1": w,
        "h3": w.rolling(3).sum(),
        "h7": w.rolling(7).sum(),
        "h14": w.rolling(14).sum(),
        "maks1_7": w.rolling(7).max(),
    }
    f["maks3_4"] = f["h3"].rolling(4).max()
    f["awal_4_30"] = w.shift(4).rolling(27).sum()
    # API_t = 0,9 * API_{t-1} + hujan_{t-1}  (hanya hari sebelumnya)
    api = np.zeros_like(w.to_numpy(dtype=float))
    x = w.to_numpy(dtype=float)
    for i in range(1, len(x)):
        api[i] = 0.9 * api[i - 1] + x[i - 1]
    f["api"] = pd.DataFrame(api, index=w.index, columns=w.columns)
    return f


def panjang(f: dict[str, pd.DataFrame], hari: pd.DatetimeIndex) -> pd.DataFrame:
    keluar = None
    for nama, df in f.items():
        s = df.loc[hari].stack().rename(nama)
        keluar = s.to_frame() if keluar is None else keluar.join(s)
    return keluar.rename_axis(["tanggal", "kode_kab"]).reset_index()


def baca(produk: str) -> pd.DataFrame:
    h = pd.read_parquet(INTERIM / f"hujan_imerg_{produk}.parquet")
    w = h.pivot(index="tanggal", columns="kode", values="hujan_mm").sort_index().astype("float64")
    if not (w.index.to_series().diff().dropna() == pd.Timedelta(days=1)).all():
        raise ValueError(f"deret {produk} tidak harian lengkap")
    return w


def main() -> None:
    late = baca("late")
    hari_dev = late.index[late.index.year.isin(TAHUN_DEV)]
    f = fitur_deret(late)

    # persentil klimatologi h3 per kab/kota dari tahun dev saja
    h3_dev = f["h3"].loc[hari_dev]
    f["h3_pctl"] = h3_dev.rank(pct=True)
    f["h3_rasio_p99"] = h3_dev / h3_dev.quantile(0.99)

    final = baca("final")
    ff = fitur_deret(final)
    hari_final = hari_dev[hari_dev <= final.index.max()]
    fin = panjang({"h3_final": ff["h3"], "awal_4_30_final": ff["awal_4_30"]}, hari_final)

    x = panjang({k: v for k, v in f.items()}, hari_dev).merge(fin, on=["tanggal", "kode_kab"], how="left")
    x["bulan"] = x["tanggal"].dt.month.astype("int8")
    x["musim_hujan"] = x["bulan"].isin(BULAN_HUJAN).astype("int8")
    doy = x["tanggal"].dt.day_of_year
    x["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
    x["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
    nama = [d[0] for d in DAFTAR]
    x = x[["kode_kab", "tanggal", *nama]].sort_values(["kode_kab", "tanggal"]).reset_index(drop=True)
    if x[nama].isna().any().any():
        raise ValueError(f"fitur kosong: {x[nama].isna().sum()[lambda s: s > 0].to_dict()}")
    x.to_parquet(INTERIM / "fitur_dev.parquet", index=False)

    tabel = AKAR / "outputs" / "tables"
    tabel.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(DAFTAR, columns=["fitur", "kelompok", "operasional", "alasan"]).to_csv(tabel / "fitur_daftar.csv", index=False)

    # Fase 4 langkah 4: korelasi antar fitur (tanpa target) dan stabilitasnya antar kelompok pulau
    num = [n for n in nama if n not in ("bulan",)]
    kor = x[num].corr(method="spearman")
    kor.round(3).to_csv(tabel / "fitur_korelasi.csv")
    kab = pd.read_csv(AKAR / "data" / "processed" / "kabkota.csv", dtype=str)
    x = x.merge(kab[["kode", "kelompok_pulau"]].rename(columns={"kode": "kode_kab"}), on="kode_kab")
    baris = []
    for g, xs in x.groupby("kelompok_pulau"):
        kg = xs[num].corr(method="spearman")
        baris.append(dict(kelompok_pulau=g, selisih_maks_vs_gabungan=round(float((kg - kor).abs().max().max()), 3),
                          median_h3=round(float(xs["h3"].median()), 2), p99_h3=round(float(xs["h3"].quantile(0.99)), 1)))
    stab = pd.DataFrame(baris)
    stab.to_csv(tabel / "fitur_stabilitas_pulau.csv", index=False)

    tinggi = [(a, b, round(kor.loc[a, b], 3)) for i, a in enumerate(num) for b in num[i + 1:] if abs(kor.loc[a, b]) >= 0.9]
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"fitur_dev.parquet: {len(x)} baris × {len(nama)} fitur, tanpa nilai kosong")
    print("pasangan |rho| >= 0,9:", tinggi)
    print(stab.to_string(index=False))


if __name__ == "__main__":
    main()
