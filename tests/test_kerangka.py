import sys
from pathlib import Path

import numpy as np
import pandas as pd

AKAR = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(AKAR / "src" / "data"), str(AKAR / "src" / "models")]

from kerangka import anggaran_kredibilitas, batas_bayar, hari_pemicu, kalibrasi_ambang  # noqa: E402


def test_jeda_tujuh_hari():
    t = pd.date_range("2020-01-01", periods=20).to_numpy()
    lewat = np.zeros(20, bool)
    lewat[[0, 3, 7, 8, 15, 16]] = True
    assert hari_pemicu(t, lewat, None, d=7).tolist() == [0, 8, 16]   # jeda <= 7 hari diblok (sama dengan aturan episode)


def test_batas_per_tahun():
    t = pd.date_range("2020-01-01", periods=100).to_numpy()
    lewat = np.ones(100, bool)
    assert len(hari_pemicu(t, lewat, 2, d=7)) == 2


def test_kredibilitas_menyusut_ke_rata2():
    n = pd.Series([0, 7, 14, 21])
    lam_hat, lam, z = anggaran_kredibilitas(n, 7)
    assert 0 < z < 1
    assert lam_hat.iloc[0] > 0 and lam_hat.iloc[-1] < 3
    assert np.isclose(lam_hat.mean(), lam)


def test_kalibrasi_mendekati_anggaran():
    rng = np.random.default_rng(1)
    t = pd.date_range("2018-01-01", "2020-12-31").to_numpy()
    x = rng.gamma(0.5, 10, len(t))
    tau = kalibrasi_ambang(t, x, k=4.0, n_tahun=3, batas=None)
    n = len(hari_pemicu(t, x >= tau, None))
    assert abs(n - 12) <= 1


def test_batas_bayar_minimal_satu():
    assert batas_bayar(0.1) == 1 and batas_bayar(1.2) == 4
