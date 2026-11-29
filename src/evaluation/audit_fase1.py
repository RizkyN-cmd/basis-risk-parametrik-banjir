"""Audit data Fase 1 terhadap gerbang go/no-go (persiapan/03-gerbang-go-no-go.md).

    python src/evaluation/audit_fase1.py

Hanya data pengembangan (TAHUN_DEV di src/data/muat.py); berkas uji tidak dibuka. Ambang di bawah
disalin dari gerbang yang disepakati 29 Nov 2026 dan tidak boleh diubah di sini.

Keluaran:
- outputs/audit_fase1.md                       laporan (semua angka dari skrip ini)
- outputs/figures/audit_fase1_kejadian_besar.png
- data/interim/audit_fase1_per_kabkota.csv     (turunan DIBI, tidak di-commit)
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402

AKAR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(AKAR / "src" / "data"))
from muat import INTERIM, TAHUN_DEV, TAHUN_UJI, muat_dibi_dev  # noqa: E402

# --- Ambang gerbang (dikunci sebelum data dilihat) ---
MIN_KAB = 50
MIN_KAB_PER_PULAU = 3
MIN_EPISODE_PER_KAB = 5
MIN_EPISODE_LATIH = 500
MIN_EPISODE_UJI = 190
MIN_PERSEN_TERISI = 70.0
MIN_AUC = 0.65
MAKS_RASIO_NOL = 2.0     # % semua-dampak-0 per tahun <= 2x median (pengganti, 29 Nov 2026)
MAKS_TAHUN_GAGAL = 2
D_EPISODE = 7          # hari (A3)
# Definisi dampak = ambang batas kejadian bencana Juklak BNPB 2023 butir a–c (deviasi 29 Nov 2026);
# butir d–f (lahan, permintaan bantuan, status darurat) tidak ada kolomnya di ekspor DIBI.
MIN_MENINGGAL = 1
MIN_ORANG = 50          # luka_sakit + menderita_mengungsi
MIN_BANGUNAN = 5        # rumah rusak R+S+B + fasilitas publik rusak (terendam tidak dihitung)
MIN_RUMAH_RUSAK_LAMA = 5  # definisi sementara pertama, hanya untuk pembanding di laporan
SUBTIPE_UTAMA = ["Banjir", "Banjir Bandang", "Banjir dan Tanah Longsor", "Banjir Genangan"]
# "Banjir Rob" (pasang laut) dikeluarkan di analisis utama audit; sensitivitas memasukkannya.

RUSAK = ["rumah_rusak_ringan", "rumah_rusak_sedang", "rumah_rusak_berat"]
FASILITAS = ["pendidikan_rusak", "rumah_ibadat_rusak", "fasyankes_rusak", "kantor_rusak"]


def kriteria_bnpb(d: pd.DataFrame) -> pd.DataFrame:
    """Tiga kolom boolean: butir a, b, c ambang batas kejadian bencana Juklak BNPB."""
    f = d.fillna({c: 0 for c in RUSAK + FASILITAS + ["meninggal", "luka_sakit", "menderita_mengungsi"]})
    return pd.DataFrame({
        "a_meninggal": f["meninggal"] >= MIN_MENINGGAL,
        "b_orang": (f["luka_sakit"] + f["menderita_mengungsi"]) >= MIN_ORANG,
        "c_bangunan": f[RUSAK + FASILITAS].sum(axis=1) >= MIN_BANGUNAN,
    }, index=d.index)


def berdampak(d: pd.DataFrame) -> pd.Series:
    return kriteria_bnpb(d).any(axis=1)
KELUAR_MD = AKAR / "outputs" / "audit_fase1.md"
KELUAR_FIG = AKAR / "outputs" / "figures" / "audit_fase1_kejadian_besar.png"
KELUAR_KAB = INTERIM / "audit_fase1_per_kabkota.csv"


def episode(kejadian: pd.DataFrame, d: int = D_EPISODE) -> pd.DataFrame:
    """Gabungkan kejadian per kab/kota: jarak ke kejadian sebelumnya <= d hari = episode sama."""
    k = kejadian.sort_values(["kode_kab", "dt"]).copy()
    jeda = k.groupby("kode_kab")["dt"].diff().dt.days
    k["no_episode"] = (jeda.isna() | (jeda > d)).cumsum()
    return (k.groupby("no_episode")
             .agg(kode_kab=("kode_kab", "first"), mulai=("dt", "min"), akhir=("dt", "max"),
                  n_kejadian=("id", "size"), rumah_rusak=("rumah_rusak", "sum"))
             .reset_index(drop=True))


def fitur_hujan(hujan: pd.DataFrame) -> pd.DataFrame:
    """Akumulasi 3 hari maksimum di jendela [t-3, t] per kab/kota (IMERG Late)."""
    w = hujan.pivot(index="tanggal", columns="kode", values="hujan_mm").sort_index()
    if not (w.index.to_series().diff().dropna() == pd.Timedelta(days=1)).all():
        raise ValueError("Deret hujan tidak harian lengkap")
    s3 = w.rolling(3).sum()
    x = s3.rolling(4).max()
    return x.stack().rename("hujan3_maks").reset_index().rename(columns={"kode": "kode_kab"})


def auc_hari(x: pd.DataFrame, positif: pd.DataFrame) -> tuple[float, int, int]:
    p = positif[["kode_kab", "tanggal"]].drop_duplicates().assign(y=1)
    m = x.merge(p, on=["kode_kab", "tanggal"], how="left").fillna({"y": 0})
    m = m.dropna(subset=["hujan3_maks"])
    return roc_auc_score(m["y"], m["hujan3_maks"]), int(m["y"].sum()), len(m)


def lulus(b: bool) -> str:
    return "**lulus**" if b else "**gagal**"


def main() -> None:
    dibi = muat_dibi_dev()
    kab = pd.read_csv(AKAR / "data" / "processed" / "kabkota.csv", dtype=str)
    pulau = dict(zip(kab["kode"], kab["kelompok_pulau"]))
    n_tahun = len(TAHUN_DEV)

    # 1. Konsistensi tanggal dan kode
    dev_txt = ", ".join(str(t) for t in TAHUN_DEV)
    cek = {
        "kolom `tahun` = tahun `dt`": bool((dibi["tahun"] == dibi["dt"].dt.year).all()),
        f"`dt` di dalam {dev_txt}": bool(dibi["dt"].dt.year.isin(list(TAHUN_DEV)).all()),
        "`id` unik": bool(~dibi["id"].duplicated().any()),
        "kode kab diawali kode provinsi": bool((dibi["kode_kab"].str[:2] == dibi["kode_provinsi"]).all()),
        "semua kode kab ada di Kemendagri 2025": bool(dibi["kode_kab"].isin(kab["kode"]).all()),
        "satu nama per kode kab": bool(dibi.groupby("kode_kab")["kabupaten"].nunique().max() == 1),
    }

    # 2. Kelengkapan isian (kolom kosong = NaN)
    banjir = dibi[dibi["nama_kejadian"].isin(SUBTIPE_UTAMA)].copy()
    kol_isian = RUSAK + ["rumah_terendam", "meninggal", "hilang", "luka_sakit", "menderita_mengungsi",
                         "pendidikan_rusak", "rumah_ibadat_rusak", "fasyankes_rusak", "kantor_rusak", "jembatan_rusak"]
    isian = pd.DataFrame({
        "terisi_%": [100 * banjir[c].notna().mean() for c in kol_isian],
        "bukan_nol_%": [100 * (banjir[c].fillna(0) > 0).mean() for c in kol_isian],
    }, index=kol_isian)
    persen_rumah_terisi = 100 * banjir[RUSAK].notna().all(axis=1).mean()
    # Pengganti kriteria isian (deviasi 29 Nov 2026)
    ada_dampak = (banjir[kol_isian].fillna(0) > 0).any(axis=1)
    persen_informatif = 100 * ada_dampak.mean()
    nol_per_tahun = 100 * (~ada_dampak).groupby(banjir["tahun"]).mean()
    batas_nol = MAKS_RASIO_NOL * nol_per_tahun.median()
    tahun_gagal = [int(t) for t, v in nol_per_tahun.items() if v > batas_nol]

    # 3. Episode berdampak
    def episodes(subtipe: list[str], lama: bool = False) -> pd.DataFrame:
        b = dibi[dibi["nama_kejadian"].isin(subtipe)].copy()
        b["rumah_rusak"] = b[RUSAK].fillna(0).sum(axis=1)
        pilih = b["rumah_rusak"] >= MIN_RUMAH_RUSAK_LAMA if lama else berdampak(b)
        return episode(b[pilih])

    ep = episodes(SUBTIPE_UTAMA)
    ep_rob = episodes(SUBTIPE_UTAMA + ["Banjir Rob"])
    ep_lama = episodes(SUBTIPE_UTAMA, lama=True)
    krit = kriteria_bnpb(banjir)
    per_kab = (ep.groupby("kode_kab").size().rename("episode_dev")
                 .reindex(kab["kode"], fill_value=0).rename_axis("kode_kab").reset_index())
    per_kab["kelompok_pulau"] = per_kab["kode_kab"].map(pulau)
    per_kab["memenuhi"] = per_kab["episode_dev"] >= MIN_EPISODE_PER_KAB
    memenuhi = per_kab[per_kab["memenuhi"]]
    per_pulau = (per_kab.groupby("kelompok_pulau")
                 .agg(kabkota=("kode_kab", "size"), memenuhi=("memenuhi", "sum"),
                      episode_dev=("episode_dev", "sum")))
    episode_latih = int(memenuhi["episode_dev"].sum())
    perkiraan_uji = memenuhi["episode_dev"].sum() / n_tahun * len(TAHUN_UJI)
    perkiraan_uji_semua = len(ep) / n_tahun * len(TAHUN_UJI)

    # 4. Hujan vs kejadian (IMERG Late, tahun dev, semua kab/kota)
    hujan = pd.read_parquet(INTERIM / "hujan_imerg_late.parquet")
    x = fitur_hujan(hujan)
    x = x[x["tanggal"].dt.year.isin(list(TAHUN_DEV))]
    b = dibi[dibi["nama_kejadian"].isin(SUBTIPE_UTAMA)].copy()
    b["rumah_rusak"] = b[RUSAK].fillna(0).sum(axis=1)
    hari_berdampak = b.loc[berdampak(b), ["kode_kab", "dt"]].rename(columns={"dt": "tanggal"})
    auc, n_pos, n_all = auc_hari(x, hari_berdampak)
    auc_mulai, n_pos_mulai, _ = auc_hari(x, ep.rename(columns={"mulai": "tanggal"}))
    x_mem = x[x["kode_kab"].isin(memenuhi["kode_kab"])]
    auc_mem, _, _ = auc_hari(x_mem, hari_berdampak)
    auc_pulau = {}
    for g, kodes in per_kab.groupby("kelompok_pulau")["kode_kab"]:
        xs = x[x["kode_kab"].isin(kodes)]
        hs = hari_berdampak[hari_berdampak["kode_kab"].isin(kodes)]
        auc_pulau[g] = auc_hari(xs, hs)[0] if len(hs) else float("nan")

    # 5. Plot enam episode dengan rumah rusak terbanyak
    besar = ep.nlargest(6, "rumah_rusak")
    hw = hujan.pivot(index="tanggal", columns="kode", values="hujan_mm")
    nama = dict(zip(kab["kode"], kab["nama"]))
    fig, ax = plt.subplots(3, 2, figsize=(11, 8), sharey=False)
    for a, (_, e) in zip(ax.ravel(), besar.iterrows()):
        r = hw.loc[e["mulai"] - pd.Timedelta(days=30): e["akhir"] + pd.Timedelta(days=10), e["kode_kab"]]
        a.bar(r.index, r.values, width=1.0, color="#4a78a8")
        a.plot(r.index, r.rolling(3).sum().values, color="#333333", lw=1, label="akumulasi 3 hari")
        a.axvspan(e["mulai"], e["akhir"] + pd.Timedelta(days=1), color="#d9534f", alpha=0.25, label="episode")
        a.set_title(f"{nama[e['kode_kab']]} ({e['mulai'].date()}), rumah rusak {int(e['rumah_rusak'])}", fontsize=9)
        a.set_ylabel("mm/hari", fontsize=8); a.tick_params(labelsize=7)
    ax[0, 0].legend(fontsize=7)
    fig.suptitle(f"Hujan IMERG Late per kab/kota di sekitar enam episode dengan rumah rusak terbanyak ({dev_txt})", fontsize=10)
    fig.tight_layout()
    KELUAR_FIG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(KELUAR_FIG, dpi=130)
    plt.close(fig)

    per_kab.to_csv(KELUAR_KAB, index=False)

    # 6. Penilaian gerbang
    pulau_ok = bool((per_pulau["memenuhi"] >= MIN_KAB_PER_PULAU).all())
    hasil = [
        ("Jumlah kab/kota memenuhi (≥ 5 episode dev)", f"{len(memenuhi)} (ambang ≥ {MIN_KAB})", len(memenuhi) >= MIN_KAB),
        ("Kab/kota memenuhi per kelompok pulau", ", ".join(f"{g} {int(v)}" for g, v in per_pulau["memenuhi"].items()) + f" (ambang ≥ {MIN_KAB_PER_PULAU} tiap kelompok)", pulau_ok),
        ("Episode berdampak data latih (kab/kota memenuhi)", f"{episode_latih} (ambang ≥ {MIN_EPISODE_LATIH})", episode_latih >= MIN_EPISODE_LATIH),
        ("Perkiraan episode uji = laju dev × 3", f"{perkiraan_uji:.0f} (ambang ≥ {MIN_EPISODE_UJI})", perkiraan_uji >= MIN_EPISODE_UJI),
        ("Kelengkapan dampak minimal (≥ 1 kolom dampak > 0)", f"{persen_informatif:.1f}% (ambang ≥ {MIN_PERSEN_TERISI:.0f}%)", persen_informatif >= MIN_PERSEN_TERISI),
        ("Kestabilan pelaporan: tahun dengan % semua-dampak-0 > 2× median", f"{len(tahun_gagal)} tahun {tahun_gagal} (median {nol_per_tahun.median():.1f}%, batas {batas_nol:.1f}%; no-go bila > {MAKS_TAHUN_GAGAL})", len(tahun_gagal) <= MAKS_TAHUN_GAGAL),
        ("AUC akumulasi 3 hari maks [t−3, t]", f"{auc:.3f} (ambang ≥ {MIN_AUC})", auc >= MIN_AUC),
    ]

    L = []
    L.append("# Audit data Fase 1")
    L.append("")
    L.append(f"Dibuat oleh `src/evaluation/audit_fase1.py` pada {date.today().isoformat()}. Data pengembangan {dev_txt} saja (2010–2013 dikeluarkan karena pelaporan tidak stabil; 2014 dan 2016 karena gagal cek Buku Data; deviasi 29 Nov 2026); berkas uji 2023–2025 tidak dibuka. Ambang dari `persiapan/03-gerbang-go-no-go.md` (disepakati 29 Nov 2026). Sumber kejadian: ekspor manual portal DIBI (jalur B, belum diverifikasi BNPB).")
    L.append("")
    L.append("Definisi audit: kejadian berdampak = subtipe " + ", ".join(SUBTIPE_UTAMA) + f" yang memenuhi ambang batas kejadian bencana Juklak BNPB 2023 butir a–c: meninggal ≥ {MIN_MENINGGAL}, atau luka + menderita/mengungsi ≥ {MIN_ORANG} orang, atau rumah rusak (ringan + sedang + berat) + fasilitas publik rusak (pendidikan, ibadat, kesehatan, kantor) ≥ {MIN_BANGUNAN} unit (deviasi 29 Nov 2026; definisi pertama: rumah rusak ≥ {MIN_RUMAH_RUSAK_LAMA}); digabung per kab/kota menjadi episode bila jaraknya ≤ {D_EPISODE} hari. Banjir Rob dikeluarkan (sensitivitas di bawah).")
    L.append("")
    L.append("## Hasil gerbang")
    L.append("")
    L.append("| Kriteria | Nilai | Status |")
    L.append("|---|---|---|")
    for k, v, ok in hasil:
        L.append(f"| {k} | {v} | {lulus(ok)} |")
    cek_buku = AKAR / "outputs" / "cek_buku_data.md"
    if cek_buku.exists():
        teks = cek_buku.read_text(encoding="utf-8")
        ringkas = next(l for l in teks.splitlines() if l.startswith("Tahun dinilai"))
        status = "**lulus**" if "Status: **lulus**" in teks else "**gagal**"
        L.append(f"| Selisih total tahunan vs Buku Data Bencana (±5%) | {ringkas} Tahun gagal dikeluarkan dari pengembangan (`outputs/cek_buku_data.md`) | {status} |")
    else:
        L.append("| Selisih total tahunan vs Buku Data Bencana (±5%) | jalankan `src/evaluation/cek_buku_data.py` | **belum dinilai** |")
    L.append("")
    L.append("## Konsistensi tanggal dan kode")
    L.append("")
    for k, ok in cek.items():
        L.append(f"- {k}: {'ya' if ok else 'TIDAK'}")
    L.append("")
    L.append("## Isian dampak (kejadian banjir utama, dev)")
    L.append("")
    L.append(f"Jumlah baris kejadian: {len(banjir)}. `terisi_%` = sel tidak kosong; `bukan_nol_%` = sel > 0.")
    L.append("")
    L.append("| Kolom | terisi % | bukan nol % |")
    L.append("|---|---|---|")
    for c, r in isian.iterrows():
        L.append(f"| `{c}` | {r['terisi_%']:.1f} | {r['bukan_nol_%']:.1f} |")
    L.append("")
    L.append(f"**Catatan isian:** ekspor portal tidak punya sel kosong; nilai yang tidak dilaporkan tidak bisa dibedakan dari nol. Kriteria lama \"isian rumah rusak terisi ≥ 70%\" ({persen_rumah_terisi:.1f}%) karena itu tidak informatif dan diganti dua kriteria di tabel gerbang (deviasi 29 Nov 2026).")
    L.append("")
    L.append("% kejadian banjir dengan semua kolom dampak = 0, per tahun dev:")
    L.append("")
    L.append("| Tahun | Kejadian | Semua dampak 0 (%) | Melewati batas |")
    L.append("|---|---|---|---|")
    n_per_tahun = banjir.groupby("tahun").size()
    for t, v in nol_per_tahun.items():
        L.append(f"| {int(t)} | {int(n_per_tahun[t])} | {v:.1f} | {'ya' if v > batas_nol else ''} |")
    L.append("")
    L.append("## Episode per kelompok pulau")
    L.append("")
    L.append("| Kelompok pulau | Kab/kota | Memenuhi (≥ 5 episode) | Episode dev |")
    L.append("|---|---|---|---|")
    for g, r in per_pulau.iterrows():
        L.append(f"| {g} | {int(r['kabkota'])} | {int(r['memenuhi'])} | {int(r['episode_dev'])} |")
    L.append(f"| **Total** | {int(per_pulau['kabkota'].sum())} | {int(per_pulau['memenuhi'].sum())} | {int(per_pulau['episode_dev'].sum())} |")
    L.append("")
    L.append(f"Kejadian banjir dev memenuhi butir a (meninggal): {100*krit['a_meninggal'].mean():.1f}%, b (orang): {100*krit['b_orang'].mean():.1f}%, c (bangunan): {100*krit['c_bangunan'].mean():.1f}%, minimal satu: {100*krit.any(axis=1).mean():.1f}%.")
    L.append("")
    L.append(f"Pembanding definisi pertama (rumah rusak ≥ {MIN_RUMAH_RUSAK_LAMA}): {len(ep_lama)} episode semua kab/kota, {int((ep_lama.groupby('kode_kab').size() >= MIN_EPISODE_PER_KAB).sum())} kab/kota memenuhi.")
    L.append("")
    L.append(f"Episode berdampak semua kab/kota: {len(ep)} (perkiraan uji dari semua kab/kota: {perkiraan_uji_semua:.0f}). Dengan Banjir Rob: {len(ep_rob)}.")
    L.append("")
    L.append("## Hujan dan kejadian")
    L.append("")
    L.append(f"AUC utama (semua kab/kota, hari kejadian berdampak vs hari lain): {auc:.3f}; {n_pos} hari positif dari {n_all} kab/kota-hari.")
    L.append("")
    L.append(f"- Hari mulai episode sebagai positif: {auc_mulai:.3f} ({n_pos_mulai} positif)")
    L.append(f"- Hanya kab/kota memenuhi: {auc_mem:.3f}")
    for g, v in auc_pulau.items():
        L.append(f"- {g}: {v:.3f}")
    L.append("")
    L.append("Catatan: hari IMERG = 07.00–07.00 WIB, tanggal DIBI = tanggal lokal; jendela [t−3, t] memuat hujan hari t yang sebagian jatuh sesudah kejadian. Hari di sekitar kejadian ikut sebagai negatif (konservatif).")
    L.append("")
    L.append("![Hujan di sekitar episode besar](figures/audit_fase1_kejadian_besar.png)")
    L.append("")
    semua_lulus = all(ok for _, _, ok in hasil)
    L.append("## Kesimpulan otomatis")
    L.append("")
    L.append(("Semua kriteria yang bisa dinilai **lulus**. " if semua_lulus else "Ada kriteria yang **gagal**; ikuti urutan perubahan di gerbang (wilayah → definisi dampak → rentang tahun → peril) dan catat di `docs/deviation_log.md`. ")
             + ("" if cek_buku.exists() else "Keputusan go/no-go final menunggu cek Buku Data Bencana."))
    KELUAR_MD.write_text("\n".join(L) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
