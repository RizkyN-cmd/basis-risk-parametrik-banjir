"""Uji sensitivitas yang dikunci (analysis_plan butir 13), LOYO di data pengembangan.

    python src/models/sensitivitas.py

Tiap skenario mengubah satu hal dari analisis utama. Regresi logistik dituning bersarang
seperti utama; T3 memakai konfigurasi tetap (t3_lgbm.PARAM_TETAP) agar waktu wajar
(dicatat di log). Hujan IMERG Final hanya untuk T1 (fitur Final lengkap tidak dibuat);
c = 1,5 hanya mengubah T2-B. Hasil ditambahkan per skenario ke
outputs/tables/sensitivitas_dev.csv.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd

AKAR = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(AKAR / "src" / "data"), str(AKAR / "src" / "models")]
import loyo  # noqa: E402
from muat import TAHUN_DEV  # noqa: E402
from t3_lgbm import oof_tetap  # noqa: E402

KELUAR = AKAR / "outputs" / "tables" / "sensitivitas_dev.csv"

SKENARIO = [
    ("utama (T3 konfigurasi tetap)", {}, "semua"),
    ("definisi longgar", {"definisi": "longgar"}, "semua"),
    ("definisi ketat", {"definisi": "ketat"}, "semua"),
    ("D = 3", {"d_episode": 3, "d_jeda": 3}, "semua"),
    ("jendela [mulai−5, akhir+1]", {"jendela": (5, 1)}, "semua"),
    ("c = 1,5", {"c_lebar": 1.5}, "t2b"),
    ("anggaran seragam", {"seragam": True}, "semua"),
    ("tanpa batas bayar", {"tanpa_batas": True}, "semua"),
    ("hujan IMERG Final", {}, "final"),
    ("semua 514 kab/kota", {"min_episode": 0}, "semua"),
]


def jalankan(nama: str, ubah: dict, mode: str) -> list[dict]:
    loyo.K = loyo.Konfig()
    for k, v in ubah.items():
        setattr(loyo.K, k, v)
    x, ep, kab = loyo.muat_data()
    keluar = []

    def tambah(model, baris):
        r, _ = loyo.ringkas(model, baris)
        keluar.append(dict(skenario=nama, **r))

    if mode == "final":
        tambah("T1 h3 Final", loyo.evaluasi_skor(x, ep, kab, "h3_final"))
        return keluar
    if mode in ("semua", "t2b"):
        b = []
        for y in TAHUN_DEV:
            nilai, _, _ = loyo.t2b_lipatan(x, ep, kab, y)
            b.append(dict(tahun=y, **nilai))
        tambah("T2-B", b)
    if mode == "semua":
        tambah("T1 h3", loyo.evaluasi_skor(x, ep, kab, "h3"))
        x["skor_lr"], _ = loyo.oof_lr(x)
        tambah("Regresi logistik", loyo.evaluasi_skor(x, ep, kab, "skor_lr"))
        x["skor_t3"] = oof_tetap(x, "tahun")
        tambah("T3 LightGBM", loyo.evaluasi_skor(x, ep, kab, "skor_t3"))
        acak, oracle = loyo.acak_oracle(ep, kab)
        keluar.append(dict(skenario=nama, model="Acak", N=acak["N"], missed=acak["missed"]))
        keluar.append(dict(skenario=nama, model="Oracle", N=oracle["N"], missed=oracle["missed"]))
    return keluar


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    sudah = set(pd.read_csv(KELUAR)["skenario"]) if KELUAR.exists() else set()
    for nama, ubah, mode in SKENARIO:
        if nama in sudah:
            continue
        t0 = time.time()
        hasil = pd.DataFrame(jalankan(nama, ubah, mode))
        hasil.round(4).to_csv(KELUAR, mode="a", header=not KELUAR.exists(), index=False)
        loyo.catat_log([dict(model=f"sensitivitas: {nama}", rincian=f"{time.time() - t0:.0f} detik; T3 konfigurasi tetap")])
        print(f"[{time.time() - t0:.0f}s] {nama}", flush=True)
        print(hasil[["model", "N", "missed", "false_share"]].round(3).to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
