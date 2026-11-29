"""Cek gerbang: total kejadian banjir nasional per tahun DIBI vs Buku Data Bencana BNPB (±5%).

    python src/evaluation/cek_buku_data.py

Hanya tahun pengembangan (lewat muat.py). Aturan pembandingan ditetapkan sebelum
dihitung (29 Nov 2026):
- Buku 2014–2016 memisahkan kategori "Banjir dan Tanah Longsor"; mulai 2017 kategori itu
  tidak ada lagi. Jadi DIBI dibandingkan dengan subtipe Banjir + Bandang + Genangan untuk
  2014–2016, ditambah "Banjir dan Tanah Longsor" mulai 2017.
- Banjir Rob dikeluarkan (buku punya kategori gelombang pasang/abrasi); sensitivitas memasukkannya.
- Satuan DIBI = jumlah kolom `jumlah_kejadian` (kejadian lintas kab/kota dibagi pecahan,
  sehingga dijumlah = hitungan nasional, sesuai Juklak butir 4b).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

AKAR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(AKAR / "src" / "data"))
from muat import TAHUN_KANDIDAT_DEV, muat_dibi_dev  # noqa: E402

TOLERANSI = 0.05
MAKS_TAHUN_GAGAL = 2

# Angka "Banjir" dari Buku Data Bencana Indonesia (data/raw/buku_data/), dibaca manual.
BUKU = {
    2014: (559, "infografis hlm. v–vi (batang puting beliung 621, tanah longsor 600, banjir 559); "
                "angka tanah longsor 600 cocok dengan teks hlm. 2; keyakinan sedang"),
    2015: (504, "teks Bab 1 hlm. 4 (\"banjir terjadi sebanyak 504 kali\"); infografis menulis 492"),
    2016: (775, "Tabel jumlah kejadian per jenis, Bab 1 (Banjir dan Tanah Longsor terpisah: 75)"),
    2017: (979, "rincian kejadian, hlm. iii dan Bab 1"),
    2018: (871, "Tabel 1.1 dan rincian kejadian; teks yang sama juga menyebut \"679 kali\""),
    2020: (1518, "infografis jumlah kejadian per jenis"),
    2022: (1531, "rincian kejadian, Bab 1"),
}
SUBTIPE_DASAR = ["Banjir", "Banjir Bandang", "Banjir Genangan"]
BTL = "Banjir dan Tanah Longsor"
KELUAR = AKAR / "outputs" / "cek_buku_data.md"


def main() -> None:
    d = muat_dibi_dev(semua_kandidat=True)
    baris = []
    for th in TAHUN_KANDIDAT_DEV:
        x = d[d["tahun"] == th]
        sub = SUBTIPE_DASAR + ([BTL] if th >= 2017 else [])
        utama = x.loc[x["nama_kejadian"].isin(sub), "jumlah_kejadian"].sum()
        rob = x.loc[x["nama_kejadian"].isin(sub + ["Banjir Rob"]), "jumlah_kejadian"].sum()
        buku, sumber = BUKU.get(th, (None, "buku tidak tersedia"))
        sel = None if buku is None else utama / buku - 1
        sel_rob = None if buku is None else rob / buku - 1
        baris.append(dict(tahun=th, buku=buku, dibi=utama, selisih=sel, dibi_rob=rob,
                          selisih_rob=sel_rob, sumber=sumber))
    t = pd.DataFrame(baris)
    dinilai = t.dropna(subset=["buku"])
    gagal = dinilai[dinilai["selisih"].abs() > TOLERANSI]
    ok = len(gagal) <= MAKS_TAHUN_GAGAL

    f = lambda v: "–" if pd.isna(v) else f"{100 * v:+.1f}%"  # noqa: E731
    L = ["# Cek DIBI vs Buku Data Bencana", "",
         "Dibuat oleh `src/evaluation/cek_buku_data.py`. Tahun pengembangan saja. Aturan pembandingan ada di docstring skrip (ditetapkan sebelum dihitung).", "",
         "| Tahun | Buku Data | DIBI | Selisih | DIBI + Rob | Selisih + Rob | Sumber angka buku |",
         "|---|---|---|---|---|---|---|"]
    for _, r in t.iterrows():
        buku = "tidak ada" if pd.isna(r["buku"]) else f"{int(r['buku'])}"
        L.append(f"| {r['tahun']} | {buku} | {r['dibi']:.0f} | {f(r['selisih'])} | {r['dibi_rob']:.0f} | {f(r['selisih_rob'])} | {r['sumber']} |")
    L += ["",
          f"Tahun dinilai: {len(dinilai)} dari {len(t)}; gagal (selisih absolut > {TOLERANSI:.0%}): {len(gagal)} {list(gagal['tahun'])}.",
          f"Aturan gerbang: tahun gagal dikeluarkan; > {MAKS_TAHUN_GAGAL} tahun gagal → no-go untuk sumber DIBI. Status: {'**lulus**' if ok else '**gagal (no-go)**'}.", "",
          "Catatan: DIBI adalah basis data hidup yang terus diperbarui, sedangkan Buku Data adalah potret saat terbit; selisih kecil wajar. Tahun tanpa buku (2019, 2021) belum dinilai."]
    KELUAR.write_text("\n".join(L) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
