"""T3: kalibrasi isotonik (silang LOYO) dan penjelasan SHAP, data pengembangan saja.

    python src/models/t3_jelaskan.py

- Isotonik: untuk tiap tahun, fungsi isotonik dilatih di skor OOF + label tahun lain lalu
  diterapkan ke tahun itu. Kalibrasi monoton, jadi urutan skor per kab/kota (dan pemicu) tidak berubah.
- SHAP: model dilatih di semua tahun pengembangan dengan konfigurasi mayoritas LOYO
  (t3_lgbm.PARAM_TETAP, 100 pohon); dijelaskan pada 50.000 baris acak (benih 42).
Keluaran: outputs/tables/t3_kalibrasi.csv, outputs/tables/t3_shap.csv,
outputs/figures/t3_kalibrasi.png, outputs/figures/t3_shap.png.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import shap  # noqa: E402
from sklearn.isotonic import IsotonicRegression  # noqa: E402
from sklearn.metrics import brier_score_loss  # noqa: E402

AKAR = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(AKAR / "src" / "data"), str(AKAR / "src" / "models")]
from loyo import SEED, muat_data  # noqa: E402
from muat import INTERIM, TAHUN_DEV  # noqa: E402
from t3_lgbm import FITUR, PARAM_TETAP, POHON_TETAP, latih  # noqa: E402

TABEL = AKAR / "outputs" / "tables"
GAMBAR = AKAR / "outputs" / "figures"


def main() -> None:
    x, ep, kab = muat_data()
    oof = pd.read_parquet(INTERIM / "oof_t3.parquet")
    x = x.merge(oof, on=["kode_kab", "tanggal"])
    x["kal"] = np.nan
    for y in TAHUN_DEV:
        m = x["tahun"] == y
        iso = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(x.loc[~m, "skor_t3"], x.loc[~m, "y"])
        x.loc[m, "kal"] = iso.predict(x.loc[m, "skor_t3"])
    dasar = float(x["y"].mean())
    x["desil"] = pd.qcut(x["kal"].rank(method="first"), 10, labels=False) + 1
    rel = x.groupby("desil").agg(prediksi=("kal", "mean"), amatan=("y", "mean"), n=("y", "size")).reset_index()
    rel.round(5).to_csv(TABEL / "t3_kalibrasi.csv", index=False)
    ringkas = pd.DataFrame([dict(ukuran="Brier mentah", nilai=brier_score_loss(x["y"], x["skor_t3"])),
                            dict(ukuran="Brier isotonik", nilai=brier_score_loss(x["y"], x["kal"])),
                            dict(ukuran="Brier prediksi rata-rata (tanpa model)", nilai=brier_score_loss(x["y"], np.full(len(x), dasar)))])
    ringkas.round(5).to_csv(TABEL / "t3_brier.csv", index=False)

    fig, ax = plt.subplots(figsize=(4.5, 4.5))
    lim = float(rel[["prediksi", "amatan"]].max().max()) * 1.05
    ax.plot([0, lim], [0, lim], color="#999999", lw=1)
    ax.plot(rel["prediksi"], rel["amatan"], "o-", color="#4a78a8")
    ax.set_xlabel("peluang prediksi (isotonik, rata-rata desil)"); ax.set_ylabel("frekuensi amatan")
    ax.set_title("Kalibrasi T3 (OOF LOYO, data pengembangan)", fontsize=9)
    fig.tight_layout(); fig.savefig(GAMBAR / "t3_kalibrasi.png", dpi=130); plt.close(fig)

    m = latih(x, PARAM_TETAP, POHON_TETAP)
    sampel = x.sample(50_000, random_state=SEED)
    sv = shap.TreeExplainer(m).shap_values(sampel[FITUR])
    sv = sv[1] if isinstance(sv, list) else sv
    imp = pd.DataFrame({"fitur": FITUR, "rata_abs_shap": np.abs(sv).mean(axis=0)}).sort_values("rata_abs_shap", ascending=False)
    imp.round(5).to_csv(TABEL / "t3_shap.csv", index=False)
    shap.summary_plot(sv, sampel[FITUR], show=False, max_display=14)
    plt.title("SHAP T3 (model semua tahun pengembangan, 50.000 baris)", fontsize=9)
    plt.tight_layout(); plt.savefig(GAMBAR / "t3_shap.png", dpi=130); plt.close()
    sys.stdout.reconfigure(encoding="utf-8")
    print(ringkas.round(4).to_string(index=False)); print(rel.round(4).to_string(index=False)); print(imp.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
