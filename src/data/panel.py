"""Fase 2: tabel kejadian banjir bersih dan dataset gabungan kab/kota × hari (tahun pengembangan).

    python src/data/panel.py

Keluaran (data/interim/, tidak di-commit):
- kejadian_banjir_dev.parquet  satu baris per laporan kejadian banjir (duplikat persis dibuang)
- panel_dev.parquet            514 kab/kota × setiap hari tahun pengembangan

Aturan (docs/decisions.md, 29 Nov 2026):
- Duplikat persis (semua kolom sama kecuali `id`) dibuang.
- Beberapa laporan di kab/kota dan tanggal yang sama digabung jadi satu baris panel dengan
  dampak dijumlah (Juklak BNPB butir 4c: satu kab/kota, hari yang sama = satu kejadian).
- Hujan = hari UTC IMERG (07.00–07.00 WIB, 08.00–08.00 WITA, 09.00–09.00 WIT) dipasangkan
  dengan tanggal lokal DIBI yang sama; tidak digeser.
- Banjir Rob disimpan terpisah (`n_rob`) dan tidak masuk hitungan banjir utama.
- Panel tidak berisi target, episode, atau fitur lag; itu Fase 3 dan 4.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

AKAR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dampak import KOLOM_DAMPAK, ROB, SUBTIPE_UTAMA, kriteria_bnpb  # noqa: E402
from muat import INTERIM, TAHUN_DEV, muat_dibi_dev  # noqa: E402

KELUAR_KEJADIAN = INTERIM / "kejadian_banjir_dev.parquet"
KELUAR_PANEL = INTERIM / "panel_dev.parquet"


def tabel_kejadian() -> tuple[pd.DataFrame, int]:
    d = muat_dibi_dev()
    d = d[d["nama_kejadian"].isin(SUBTIPE_UTAMA + [ROB])].copy()
    kunci = [c for c in d.columns if c not in ("id", "berkas_sumber")]
    dup = d.duplicated(subset=kunci)
    d = d[~dup].copy()
    k = kriteria_bnpb(d)
    d = pd.concat([d, k], axis=1)
    d["memenuhi_bnpb"] = k.any(axis=1)
    d["rob"] = d["nama_kejadian"] == ROB
    kol = ["id", "kode_kab", "dt", "tahun", "bulan", "nama_kejadian", "rob", "jumlah_kejadian",
           *KOLOM_DAMPAK, "a_meninggal", "b_orang", "c_bangunan", "memenuhi_bnpb"]
    return d[kol].sort_values(["kode_kab", "dt", "id"]).reset_index(drop=True), int(dup.sum())


def bangun_panel(kej: pd.DataFrame) -> pd.DataFrame:
    kab = pd.read_csv(AKAR / "data" / "processed" / "kabkota.csv", dtype=str)
    hujan = pd.read_parquet(INTERIM / "hujan_imerg_late.parquet").rename(columns={"hujan_mm": "hujan_late"})
    final = pd.read_parquet(INTERIM / "hujan_imerg_final.parquet").rename(columns={"hujan_mm": "hujan_final"})
    hujan = hujan.merge(final, on=["kode", "tanggal"], how="left")
    hujan = hujan[hujan["tanggal"].dt.year.isin(TAHUN_DEV)]

    utama = kej[~kej["rob"]]
    agg = {c: "sum" for c in KOLOM_DAMPAK}
    harian = (utama.groupby(["kode_kab", "dt"])
                   .agg(n_laporan=("id", "size"), memenuhi_bnpb=("memenuhi_bnpb", "any"), **{c: (c, "sum") for c in agg})
                   .reset_index())
    rob = kej[kej["rob"]].groupby(["kode_kab", "dt"]).size().rename("n_rob").reset_index()

    p = (hujan.rename(columns={"kode": "kode_kab"})
              .merge(harian.rename(columns={"dt": "tanggal"}), on=["kode_kab", "tanggal"], how="left")
              .merge(rob.rename(columns={"dt": "tanggal"}), on=["kode_kab", "tanggal"], how="left"))
    p["n_laporan"] = p["n_laporan"].fillna(0).astype("int16")
    p["n_rob"] = p["n_rob"].fillna(0).astype("int16")
    p["ada_banjir"] = p["n_laporan"] > 0
    p["memenuhi_bnpb"] = p["memenuhi_bnpb"].fillna(False).astype(bool)
    for c in KOLOM_DAMPAK:
        p[c] = p[c].fillna(0).astype("int32")
    p["tahun"] = p["tanggal"].dt.year.astype("int16")
    p["bulan"] = p["tanggal"].dt.month.astype("int8")
    p = p.merge(kab[["kode", "kode_provinsi", "kelompok_pulau"]].rename(columns={"kode": "kode_kab"}), on="kode_kab")
    kol = ["kode_kab", "kode_provinsi", "kelompok_pulau", "tanggal", "tahun", "bulan", "hujan_late", "hujan_final",
           "ada_banjir", "n_laporan", "memenuhi_bnpb", "n_rob", *KOLOM_DAMPAK]
    return p[kol].sort_values(["kode_kab", "tanggal"]).reset_index(drop=True)


def periksa(p: pd.DataFrame, kej: pd.DataFrame) -> None:
    hari = p.groupby("kode_kab")["tanggal"].nunique()
    if hari.nunique() != 1:
        raise ValueError("Jumlah hari tidak sama antar kab/kota")
    if p.duplicated(["kode_kab", "tanggal"]).any():
        raise ValueError("Kunci kab/kota × tanggal ganda")
    if p["hujan_late"].isna().any():
        raise ValueError("Hujan Late hilang")
    utama = kej[~kej["rob"]]
    if int(p["n_laporan"].sum()) != len(utama):
        raise ValueError("Ada laporan kejadian yang tidak masuk panel (kode atau tanggal di luar panel)")
    if not set(p["tahun"].unique()) <= set(TAHUN_DEV):
        raise ValueError("Ada tahun di luar pengembangan")


def main() -> None:
    kej, n_dup = tabel_kejadian()
    p = bangun_panel(kej)
    periksa(p, kej)
    kej.to_parquet(KELUAR_KEJADIAN, index=False)
    p.to_parquet(KELUAR_PANEL, index=False)
    akar = lambda x: x.relative_to(AKAR)  # noqa: E731
    print(f"{akar(KELUAR_KEJADIAN)}: {len(kej)} laporan (duplikat persis dibuang: {n_dup})")
    print(f"{akar(KELUAR_PANEL)}: {len(p)} baris = {p['kode_kab'].nunique()} kab/kota × "
          f"{p['tanggal'].nunique()} hari; tahun {sorted(p['tahun'].unique().tolist())}; "
          f"hujan_final kosong {int(p['hujan_final'].isna().sum())}")


if __name__ == "__main__":
    main()
