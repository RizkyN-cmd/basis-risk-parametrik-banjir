import sys
from pathlib import Path

import pandas as pd

AKAR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AKAR / "src" / "data"))

from target import cocokkan, episode_dari_hari  # noqa: E402

T = pd.Timestamp


def hari(*tgl, kode="a"):
    return pd.DataFrame({"kode_kab": kode, "tanggal": [T(x) for x in tgl]})


def test_episode_gabung_jarak_d():
    e = episode_dari_hari(hari("2020-01-01", "2020-01-08", "2020-01-16"), d=7)
    assert len(e) == 2                                   # 1 dan 8 gabung (jeda 7); 16 terpisah (jeda 8)
    assert e.loc[0, "akhir"] == T("2020-01-08") and e.loc[0, "n_hari"] == 2


def test_episode_per_kab_terpisah():
    h = pd.concat([hari("2020-01-01"), hari("2020-01-02", kode="b")])
    assert len(episode_dari_hari(h, d=7)) == 2


def test_cocok_jendela_batas():
    ep = pd.DataFrame({"kode_kab": ["a"], "mulai": [T("2020-01-10")], "akhir": [T("2020-01-12")]})
    for tgl, harap in [("2020-01-06", False), ("2020-01-07", True), ("2020-01-12", True), ("2020-01-13", False)]:
        e_ok, _ = cocokkan(hari(tgl), ep, jendela=(3, 0))
        assert bool(e_ok.iloc[0]) is harap, tgl
    e_ok, _ = cocokkan(hari("2020-01-13"), ep, jendela=(5, 1))
    assert e_ok.iloc[0]


def test_cocok_satu_satu():
    ep = pd.DataFrame({"kode_kab": ["a"], "mulai": [T("2020-01-10")], "akhir": [T("2020-01-10")]})
    pm = hari("2020-01-08", "2020-01-09", kode="a")
    e_ok, p_ok = cocokkan(pm, ep)
    assert e_ok.tolist() == [True]
    assert p_ok.tolist() == [True, False]               # pemicu kedua tidak ikut terhitung


def test_cocok_beda_kab_tidak_cocok():
    ep = pd.DataFrame({"kode_kab": ["a"], "mulai": [T("2020-01-10")], "akhir": [T("2020-01-10")]})
    e_ok, p_ok = cocokkan(hari("2020-01-10", kode="b"), ep)
    assert not e_ok.iloc[0] and not p_ok.iloc[0]
